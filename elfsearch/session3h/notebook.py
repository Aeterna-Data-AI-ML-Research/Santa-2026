# Reuse the checked model files, program decoder and referee from the preceding cells.
adaptive = study['adaptive_session']
assert hashlib.sha256(adaptive['native'].encode()).hexdigest() == adaptive['sha256']
trial_audit['session_trials'] = []
trial_audit['session_score'] = adaptive['score']
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for name, contents in study['sources'].items():
        (root / name).write_text(contents)
    for source, header in [('residual.cpp', 'v21_core.hpp'), ('learn.cpp', 'learn_core.hpp')]:
        (root / header).write_text(study['sources'][source].split('int main(', 1)[0])
    (root / 'hyperwalk.cpp').write_bytes(hw_path.read_bytes())
    (root / 'value.txt').write_text(adaptive['coefficients'])
    (root / 'evolve.cpp').write_text(adaptive['native'])
    subprocess.run(['g++', '-O3', '-std=c++20', '-march=native', '-DWITH_HYPERWALK',
                    'evolve.cpp', '-o', 'evolve'], cwd=root, check=True)
    initial = study['fixtures']['live']
    for mode in ('hybrid', 'value', 'neural', 'deep'):
        started = time.monotonic()
        output = subprocess.run([str(root/'evolve'), mode, '2', '24681', str(root), str(root/'value.txt')],
                                cwd=root, input=encode(focus, initial)+'0\n',
                                text=True, capture_output=True, timeout=45, check=True)
        candidate = decode(focus, initial, output.stdout)
        peak = ElfVM.verify(focus, candidate)
        trial_audit['session_trials'].append(dict(engine=mode, seed=24681, budget=2,
            wall=time.monotonic()-started, steps=len(candidate), peak=peak,
            program=candidate, log=output.stderr.strip()))
        print(mode, len(initial), '→', len(candidate), 'peak', peak)
(WORK/'strategy_evaluation.json').write_text(json.dumps(trial_audit, indent=2))
