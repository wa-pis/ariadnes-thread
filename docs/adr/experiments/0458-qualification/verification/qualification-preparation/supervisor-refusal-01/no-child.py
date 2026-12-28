import runpy,subprocess,sys
def forbidden(*args,**kwargs):
 raise RuntimeError("REVIEW_FORBIDS_EVERY_CHILD_LAUNCH")
subprocess.Popen=forbidden
sys.argv=sys.argv[1:]
runpy.run_path(sys.argv[0],run_name="__main__")
