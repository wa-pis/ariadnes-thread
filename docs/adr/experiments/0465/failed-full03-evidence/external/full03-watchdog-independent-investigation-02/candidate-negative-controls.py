"""Finite held02 controls; only private signal state and the one candidate oracle."""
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
spec=importlib.util.spec_from_file_location('external_held02_candidate',HERE/'candidate_test.py');candidate=importlib.util.module_from_spec(spec);spec.loader.exec_module(candidate)
assert hashlib.sha256((HERE/'candidate_test.py').read_bytes()).hexdigest()=='9a1201906ccd26212dfef943d682c7827033ffd20d8371bbf33cfb8a24746fa3'
real_watchdog=derived._episode_watchdog
real_mask,real_signal,real_timer=signal.pthread_sigmask,signal.signal,signal.setitimer
before_handler=signal.getsignal(signal.SIGALRM);before_timer=signal.getitimer(signal.ITIMER_REAL);before_mask=real_mask(signal.SIG_BLOCK,set())
assert before_timer==(0.,0.) and signal.SIGALRM not in signal.sigpending()
results=[]
for damage in ('unarmed-before-request','nonraising-handler','blocked-before-request','timer-leak','handler-not-restored','omit-entry-unblock','omit-blocked-mask-restoration'):
 @contextmanager
 def mutated(deadline,damage=damage):
  if damage=='unarmed-before-request':yield;return
  try:
   with real_watchdog(deadline):
    if damage=='nonraising-handler':real_signal(signal.SIGALRM,lambda signum,frame:None)
    if damage=='blocked-before-request':real_mask(signal.SIG_BLOCK,{signal.SIGALRM})
    yield
  finally:
   if damage=='timer-leak':real_timer(signal.ITIMER_REAL,candidate.trial._CAPS['total'])
   if damage=='handler-not-restored':real_signal(signal.SIGALRM,lambda signum,frame:None)
 def faulty_mask(how,values,damage=damage):
  if damage=='omit-entry-unblock' and how==signal.SIG_UNBLOCK and signal.SIGALRM in values:
   return real_mask(signal.SIG_BLOCK,set())
  if damage=='omit-blocked-mask-restoration' and how==signal.SIG_SETMASK and signal.SIGALRM in values:
   return real_mask(signal.SIG_BLOCK,set())
  return real_mask(how,values)
 try:
  with pytest.MonkeyPatch.context() as monkeypatch:
   monkeypatch.setattr(derived,'_episode_watchdog',mutated)
   if damage in ('omit-entry-unblock','omit-blocked-mask-restoration'):
    monkeypatch.setattr(signal,'pthread_sigmask',faulty_mask)
   try:candidate.test_watchdog_is_active_before_first_request_read(HERE/('manufactured-'+damage),monkeypatch)
   except AssertionError as error:
    frames=traceback.extract_tb(error.__traceback__)
    results.append({'damage':damage,'refused':True,'exception':type(error).__name__,'message':str(error),'candidate_frame':next(({'line':f.lineno,'code':f.line} for f in reversed(frames) if f.filename.endswith('candidate_test.py')),None)})
   else:raise AssertionError('candidate accepted '+damage)
  assert signal.getitimer(signal.ITIMER_REAL)==before_timer
  assert signal.getsignal(signal.SIGALRM)==before_handler
  assert real_mask(signal.SIG_BLOCK,set())==before_mask
  assert signal.SIGALRM not in signal.sigpending()
 finally:
  # Cleanup cannot be bypassed by the injected production primitive faults.
  real_mask(signal.SIG_BLOCK,{signal.SIGALRM});real_timer(signal.ITIMER_REAL,0)
  if signal.SIGALRM in signal.sigpending():signal.sigwait({signal.SIGALRM})
  real_signal(signal.SIGALRM,before_handler);real_mask(signal.SIG_SETMASK,before_mask)
report={'schema':'ariadna-watchdog-held02-finite-negative-controls-v1','passed':True,'candidate_sha256':hashlib.sha256((HERE/'candidate_test.py').read_bytes()).hexdigest(),'controls':results,'count':len(results),'scope':'Seven explicitly named faults, each once against the same candidate function; no retry-until-green or other project node.','held02_coverage_gap_closed':['Incoming SIGALRM blocked and callable sentinel force actual unblock/handler replacement.','Omitting unblock fails at request mask oracle; omitting blocked-mask restoration fails post mask oracle.'],'all_private_signal_states_restored':True,'real_primitives_used_for_safety_cleanup':True,'scientific_imports':[],'canonical_writes':0,'physical_integrations':0,'other_process_signals':0}
with (HERE/'candidate-negative-controls.json').open('x') as f:f.write(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps({'passed':True,'negative_controls':len(results),'all_private_signal_states_restored':True}))
