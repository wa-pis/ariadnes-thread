"""Regenerate six standalone figures with the pinned new default overlay.

The original independent frontier and all earlier figures remain preserved.
"""
from pathlib import Path
import importlib.util
import json
import hashlib

OUT=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('independent_frontier_study',OUT/'study.py')
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
np,plt,h=s.np,s.plt,s.h

def plots(front,sensitivities,alternatives,selection):
    plt.rcParams.update({'figure.dpi':140,'font.size':10,'axes.grid':True,'grid.alpha':.22})
    x=np.array([p['worst_speed_gain_lower_m_s'] for p in front['points']]);y=np.array([p['worst_position_gain_m'] for p in front['points']])/1000
    labels={'old-E47-published':'Original E47','repaired-E47-unpublished':'Repaired E47','P2':'P2 control point','new-E47-default':'New default (fixed box envelope)'}
    def overlay(ax):
        for name,label in labels.items():
            a=alternatives[name];ax.scatter([a['worst_speed_gain_m_s']],[a['worst_position_gain_m']/1000],s=40,label=label,zorder=4)
        for name,s in selection['continuous_selections'].items():
            ax.scatter([s['worst_speed_gain_m_s']],[s['worst_position_gain_m']/1000],marker='x',s=55,label=name)
    fig,ax=plt.subplots(figsize=(8,5));ax.plot(x,y,'o-',ms=2,label='Joint epsilon frontier');overlay(ax)
    ax.set(xlabel='Worst fine/coarse speed improvement (m/s)',ylabel='Worst position improvement (km)',title='Saved scoped affine frontier; no physical validation');ax.legend(fontsize=8);fig.tight_layout();fig.savefig(OUT/'01-position-vs-speed.png');plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,5));ax.plot(x,y,'o-',ms=3);overlay(ax)
    ax.set(xlim=(front['beta_max_inner_m_s']*.975,front['beta_max_inner_m_s']*1.00002),ylim=(-.02,4),xlabel='Worst speed improvement (m/s)',ylabel='Worst position improvement (km)',title='Near the attainable speed maximum');ax.legend(fontsize=8);fig.tight_layout();fig.savefig(OUT/'02-speed-maximum-zoom.png');plt.close(fig)
    fig,(ax,bx)=plt.subplots(1,2,figsize=(11,4.6));ax.plot(x,y,'-',label='Joint frontier');overlay(ax)
    ax.set(xlabel='Worst speed gain (m/s)',ylabel='Worst position gain (km)',title='Original and repaired selection');ax.legend(fontsize=7)
    pts=front['points'];sc=selection['attainable_scales'];u=[(p['worst_position_gain_m']-sc['position_nadir_m'])/sc['position_range_m'] for p in pts];v=[(p['worst_speed_gain_lower_m_s']-sc['speed_nadir_m_s'])/sc['speed_range_m_s'] for p in pts]
    bx.plot(v,u,label='Joint frontier');
    for name in ('old-E47-published','repaired-E47-unpublished','new-E47-default'):
        a=alternatives[name];m=a['attainable_range_metrics'];bx.scatter([m['speed_utility']],[m['position_utility']],label=labels[name],s=35)
    bx.plot([0,1],[1,0],'--',color='gray',label='Endpoint chord');bx.set(xlabel='Attainable speed utility',ylabel='Attainable position utility',title='Attainable-range normalization');bx.legend(fontsize=8);fig.tight_layout();fig.savefig(OUT/'03-original-point-and-normalized-front.png');plt.close(fig)
    fig,(ax,bx)=plt.subplots(2,1,figsize=(8,6),sharex=True)
    ax.plot(x,[p['gains']['fine']['position_gain_m']-p['gains']['coarse']['position_gain_m'] for p in pts]);bx.plot(x,[(p['gains']['fine']['speed_gain_m_s']-p['gains']['coarse']['speed_gain_m_s'])*1e6 for p in pts]);
    ax.axvline(alternatives['new-E47-default']['worst_speed_gain_m_s'],color='tab:red',ls='--',label='New default');ax.legend(fontsize=8);bx.axvline(alternatives['new-E47-default']['worst_speed_gain_m_s'],color='tab:red',ls='--');
    ax.set(ylabel='Fine minus coarse position gain (m)',title='Resolution disagreement is not a nonlinear error bound');bx.set(xlabel='Worst speed improvement (m/s)',ylabel='Fine minus coarse speed gain (micrometres/s)');fig.tight_layout();fig.savefig(OUT/'04-fine-coarse-disagreement.png');plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,5));
    for f in sensitivities+[front]:ax.plot([p['worst_speed_gain_lower_m_s'] for p in f['points']],[p['worst_position_gain_m']/1000 for p in f['points']],'o-',ms=3,label=f'R={f["radius"]:.5f}')
    a=alternatives['new-E47-default'];ax.scatter([a['worst_speed_gain_m_s']],[a['worst_position_gain_m']/1000],marker='x',s=60,label='New default at R=0.125');
    ax.set(xlabel='Worst speed improvement (m/s)',ylabel='Worst position improvement (km)',title='Trust-box sensitivity within the measured cap');ax.legend();fig.tight_layout();fig.savefig(OUT/'05-trust-cap-sensitivity.png');plt.close(fig)
    fig,(ax,bx)=plt.subplots(2,1,figsize=(9,6.5),sharex=True)
    names=['box z3','box z4','box z6','position fine','position coarse','speed fine','speed coarse']
    active=np.array([[float(axis in p['active_box_axes']) for axis in h.AXES]+[float(k in p['active_position_levels']) for k in ('fine','coarse')]+[float(k in p['active_speed_levels']) for k in ('fine','coarse')] for p in pts]).T
    edges=np.r_[x[0],(x[:-1]+x[1:])/2,x[-1]]
    ax.axvline(alternatives['new-E47-default']['worst_speed_gain_m_s'],color='tab:red',ls='--');bx.axvline(alternatives['new-E47-default']['worst_speed_gain_m_s'],color='tab:red',ls='--',label='New default');
    ax.pcolormesh(edges,np.arange(8)-.5,active,cmap='Blues',vmin=0,vmax=1,shading='flat');ax.set(yticks=range(7),yticklabels=names,title='Active constraints; open blocks have no active closed-block envelope gate')
    bx.plot(x,[p['uncertainty']['column_envelope_SI'][0] for p in pts],label='Empirical column position envelope (m)');bx.plot(x,[p['diagonal_even_proxy']['fine']['norms_SI'][0] for p in pts],label='Diagonal even proxy position norm (m)');bx.set(xlabel='Worst speed improvement (m/s)',ylabel='Diagnostic residual scale (m)');bx.legend(fontsize=8);fig.tight_layout();fig.savefig(OUT/'06-active-constraints-and-uncertainty.png');plt.close(fig)


def main():
    report=json.loads((OUT/'report.json').read_text())
    extension=json.loads((OUT/'new-default-independent-extension.json').read_text())
    alternatives=dict(report['algorithm_comparisons'])
    alternatives['new-E47-default']=extension['new_selector']
    plots(report['frontier'],report['sensitivity_frontiers'],alternatives,report['selection_comparison'])
    (OUT/'figures-new-default-receipt.json').write_text(json.dumps({'driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'source_sha256':extension['production_source_sha256'],'figures':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('[0-9][0-9]-*.png'))},'physical_integrations':0,'canonical_writes':0},indent=2,sort_keys=True)+'\n')

if __name__=='__main__':main()
