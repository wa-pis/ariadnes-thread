from pathlib import Path
import datetime,gzip,hashlib,json,time
root=Path('/private/tmp/ariadna-e46-recovery-retained-20261226/run')
record=Path('/private/tmp/e46-scientific-redirect-observation-01.json')
evidence=Path('/private/tmp/e46-negative-probe-prediction-comparison-01.md')
assert evidence.is_file() and not record.exists() and not (root/'cancel.request').exists()
while not (root/'process.json').exists():
    cases=sorted((root/'observations').glob('case-*'))
    if cases:
        folder=cases[-1]
        arc=folder/'right/arc.json.gz'
        if arc.is_file():
            try:
                value=json.loads(gzip.decompress(arc.read_bytes()))
                left=json.loads((folder/'left/result.json').read_bytes())
            except (OSError,EOFError,json.JSONDecodeError):
                time.sleep(.1);continue
            if value.get('status')=='complete' and left.get('complete') is True:
                current=sorted((root/'observations').glob('case-*'))[-1]
                if current != folder:
                    continue
                now=datetime.datetime.now(datetime.timezone.utc).isoformat()
                why={'reason':'revise-scalar-selection-versus-two-block-gate','requested_utc':now,'trigger':'completed negative-azimuth T2 probe confirms robust joint improvement already predicted by the initial surrogate; scalar selection instead worsens velocity','evidence_path':str(evidence),'evidence_sha256':hashlib.sha256(evidence.read_bytes()).hexdigest(),'remaining_refresh_proven_useless':False,'scientific_tolerances_changed':False,'probe_promoted_to_accepted':False}
                with (root/'cancel.request').open('x') as stream:
                    stream.write(json.dumps(why,sort_keys=True,indent=2)+'\n')
                note={'request':why,'observed_current_case':folder.name,'observed_right_status':value.get('status'),'observed_left_complete':left.get('complete'),'observed_right_bytes':arc.stat().st_size,'observed_native_collection_finished_before_request':True,'observation_record_already_present':(folder/'observation.json').exists(),'next_case_absent_at_observation':current==folder,'guaranteed_boundary_claim':False,'observed_actual_outcome_pending':True}
                with record.open('x') as stream:stream.write(json.dumps(note,sort_keys=True,indent=2)+'\n')
                print(json.dumps(note,sort_keys=True),flush=True)
                break
    time.sleep(.1)
else:
    raise SystemExit('campaign already ended; cancellation not written')
