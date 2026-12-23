#import <Foundation/Foundation.h>
#import <Metal/Metal.h>

#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstring>

static id<MTLDevice> device;
static id<MTLCommandQueue> queue;
static id<MTLComputePipelineState> fill, split, horner;
static char failure[2048];

static int fail(NSString *message) {
    std::snprintf(failure, sizeof(failure), "%s", [message UTF8String]);
    return 1;
}

extern "C" const char *shared_helper_error() { return failure; }

extern "C" int shared_helper_initialize(const char *source) {
    @autoreleasepool {
        device = MTLCreateSystemDefaultDevice();
        if (!device) return fail(@"Metal device is unavailable to this process");
        queue = [device newCommandQueue];
        NSError *error = nil;
        auto library = [device newLibraryWithSource:[NSString stringWithUTF8String:source]
                                            options:nil error:&error];
        if (!library) return fail([error localizedDescription]);
        fill = [device newComputePipelineStateWithFunction:[library newFunctionWithName:@"fill_index"] error:&error];
        split = [device newComputePipelineStateWithFunction:[library newFunctionWithName:@"find_splits"] error:&error];
        horner = [device newComputePipelineStateWithFunction:[library newFunctionWithName:@"find_horner"] error:&error];
        if (!fill || !split || !horner) return fail([error localizedDescription]);
        return 0;
    }
}

extern "C" int shared_helper_search(const uint64_t *roots, const uint64_t *one,
                                     const uint64_t *meta, uint32_t *result, uint32_t *stats) {
    @autoreleasepool {
        constexpr auto shared = MTLResourceStorageModeShared;
        const uint64_t slots = meta[4] + 1;
        const uint64_t capacity = meta[5];
        const uint64_t pairs = 4 * (meta[2] + 1) * meta[3];
        auto bases = [device newBufferWithBytes:roots length:meta[2] * sizeof(uint64_t) options:shared];
        auto second = [device newBufferWithBytes:one length:meta[3] * sizeof(uint64_t) options:shared];
        auto table = [device newBufferWithLength:slots * sizeof(uint32_t) options:shared];
        auto output = [device newBufferWithLength:capacity * 7 * sizeof(uint32_t) options:shared];
        auto counters = [device newBufferWithLength:2 * sizeof(uint32_t) options:shared];
        if (!bases || !second || !table || !output || !counters) return fail(@"GPU buffer allocation failed");
        std::memset([table contents], 0, slots * sizeof(uint32_t));
        std::memset([counters contents], 0, 2 * sizeof(uint32_t));

        auto command = [queue commandBuffer];
        const auto dispatch = [&](id<MTLComputePipelineState> pipeline, uint64_t threads) {
            auto encoder = [command computeCommandEncoder];
            [encoder setComputePipelineState:pipeline];
            [encoder setBuffer:bases offset:0 atIndex:0];
            [encoder setBuffer:second offset:0 atIndex:1];
            [encoder setBytes:meta length:7 * sizeof(uint64_t) atIndex:2];
            [encoder setBuffer:table offset:0 atIndex:3];
            [encoder setBuffer:output offset:0 atIndex:4];
            [encoder setBuffer:counters offset:0 atIndex:5];
            const auto width = std::min<NSUInteger>(256, pipeline.maxTotalThreadsPerThreadgroup);
            [encoder dispatchThreads:MTLSizeMake(threads, 1, 1) threadsPerThreadgroup:MTLSizeMake(width, 1, 1)];
            [encoder endEncoding];
        };
        dispatch(fill, pairs + meta[2] + meta[3]);
        dispatch(split, slots);
        dispatch(horner, meta[2] * meta[2] * 36);
        [command commit];
        [command waitUntilCompleted];
        if (command.status != MTLCommandBufferStatusCompleted) return fail([[command error] localizedDescription]);
        std::memcpy(stats, [counters contents], 2 * sizeof(uint32_t));
        std::memcpy(result, [output contents], std::min<uint64_t>(capacity, stats[0]) * 7 * sizeof(uint32_t));
        return 0;
    }
}
