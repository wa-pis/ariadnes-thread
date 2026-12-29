from pathlib import Path
root=Path(__file__).parent
source=(root/'render_report.v7.py').read_text()
old="""        assert 'show' in committed_argv and committed_argv[-1].startswith(head+':')
        qrelative=Path(release['qualification']['descriptor']['path']).relative_to(REPO)
        assert committed_argv[-1]==head+':'+str(qrelative)
"""
new="""        assert 'show' in committed_argv
        qrelative=Path(release['qualification']['descriptor']['path']).relative_to(REPO)
        assert committed_argv[-1] in (head+':'+str(qrelative),'HEAD:'+str(qrelative))
        # The recorder admits literal HEAD:Q. Raw bytes and actual preflight
        # separately bind the same retained published HEAD and Q digest.
"""
assert old in source;source=source.replace(old,new)
source=source.replace("'released-v7-campaign' if full_qualification_complete else 'make-v7-campaign' if args.make_results else 'pending-v7-campaign'","'first-proposal-qualified-v8-campaign-pending' if full_qualification_complete else 'make-v8-campaign-pending' if args.make_results else 'pending-v8-campaign'")
source=source.replace("benchmark=load(benchmark_path)","benchmark=load(benchmark_path)\nbenchmark_verification_path=ROOT/'qualification/learning-policy-benchmark-01/verification.json'\nbenchmark_verification=load(benchmark_verification_path)\nassert benchmark_verification['results']['sha256']==descriptor(benchmark_path)['sha256']")
source=source.replace("'learning_policy_retrospective_benchmark':benchmark,","'learning_policy_retrospective_benchmark':benchmark,'learning_benchmark_verification':benchmark_verification,'learning_benchmark_verification_descriptor':descriptor(benchmark_verification_path),")
with (root/'render_report.v8.py').open('x') as stream:stream.write(source)
