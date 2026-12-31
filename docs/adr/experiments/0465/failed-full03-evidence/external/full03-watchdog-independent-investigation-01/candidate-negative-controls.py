"""Finite broken-contract controls against only the proposed watchdog oracle."""
from contextlib import contextmanager
from pathlib import Path
import hashlib,importlib.abc,importlib.util,json,signal,sys,traceback
class ForbidScience(importlib.abc.MetaPathFinder):
 def find_spec(self,fullname,path=None,target=None):
  if fullname.split('.')[0] in {'tudatpy','spiceypy','numpy','scipy'}:raise AssertionError('forbidden scientific import: '+fullname)
sys.meta_path.insert(0,ForbidScience())
import pytest
from space_nav import research_sensitivity_derived as derived
HERE=Path(__file__).parent
spec=importlib.util.spec_from_file_location('external_watchdog_candidate',HERE/'candidate_test.py');candidate=importlib.util.module_from_spec(spec);spec.loader.exec_module(candidate)
real=derived._episode_watchdog
before_handler=signal.getsignal(signal.SIGALRM);before_timer=signal.getitimer(signal.ITIMER_REAL);before_mask=signal.pthread_sigmask(signal.SIG_BLOCK,set());assert before_timer==(0.,0.)
results=[]
for damage in ('unarmed-before-request','nonraising-handler','blocked-before-request','timer-leak','handler-not-restored'):
 @contextmanager
 def mutated(deadline,damage=damage):
  if damage=='unarmed-before-request':yield;return
  try:
   with real(deadline):
    if damage=='nonraising-handler':signal.signal(signal.SIGALRM,lambda signum,frame:None)
    if damage=='blocked-before-request':signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM})
    yield
  finally:
   if damage=='timer-leak':signal.setitimer(signal.ITIMER_REAL,candidate.trial._CAPS['total'])
   if damage=='handler-not-restored':signal.signal(signal.SIGALRM,lambda signum,frame:None)
 try:
  with pytest.MonkeyPatch.context() as monkeypatch:
   monkeypatch.setattr(derived,'_episode_watchdog',mutated)
   try:candidate.test_watchdog_is_active_before_first_request_read(HERE/('manufactured-'+damage),monkeypatch)
   except AssertionError as error:
    frames=traceback.extract_tb(error.__traceback__)
    results.append({'damage':damage,'refused':True,'exception':type(error).__name__,'message':str(error),'candidate_frame':next(({'line':f.lineno,'code':f.line} for f in reversed(frames) if f.filename.endswith('candidate_test.py')),None)})
   else:raise AssertionError('candidate accepted '+damage)
  assert signal.getitimer(signal.ITIMER_REAL)==before_timer
  assert signal.getsignal(signal.SIGALRM)==before_handler
  assert signal.pthread_sigmask(signal.SIG_BLOCK,set())==before_mask
 finally:
  signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,before_handler);signal.pthread_sigmask(signal.SIG_SETMASK,before_mask)
report={'schema':'ariadna-watchdog-oracle-finite-negative-controls-v1','passed':True,'candidate_sha256':hashlib.sha256((HERE/'candidate_test.py').read_bytes()).hexdigest(),'controls':results,'count':len(results),'scope':'Five explicitly declared broken watchdog boundaries, each executed once against only the candidate function. No retry loop, other project test, scientific dispatch or full-process signal.','all_private_signal_states_restored':True,'scientific_imports':[],'canonical_writes':0,'physical_integrations':0}
with (HERE/'candidate-negative-controls.json').open('x') as f:f.write(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps({'passed':True,'negative_controls':len(results),'all_private_signal_states_restored':True}))
