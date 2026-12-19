"""Plot tuning spot checks and the beat-like partial modulation in private audio."""
import argparse
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from compare import Stream,table,cent,med

def render(args):
    root=args.root;ref=root/'reference'
    guitar=table(ref/'guitars/tracks.csv')
    g=np.array([(float(x['time_s']),float(x['estimated_hz'])) for x in guitar
                if x['clip']=='86' and 99.4<=float(x['time_s'])<=100.5 and x['estimated_hz']])
    harp=table(ref/'tuning/ramps.csv')
    h=np.array([(float(x['video_s']),float(x['coarse_hz'])) for x in harp
                if x['section']=='low_up_1' and x['coarse_hz']])
    rows=table(ref/'tuning/sustain.csv')
    beat=np.array([(float(x['video_s']),float(x['band_573_dbfs'])) for x in rows])
    valleys=[float(x['video_s']) for x in rows if x['trough_prominence_573_db']]
    offsets={int(r['clip']):float(r['audio_start_s']) for r in table(root/'manifest.csv')}
    colors=('#c56724','#066d9e')
    fig,axes=plt.subplots(3,2,figsize=(12,9.3),layout='constrained',sharey='row')
    labels=('v0.0.8',args.label)
    for col,mode in enumerate(('standard','strong')):
        for r,(n,title,a,b,reference) in enumerate([
            (86,'Guitar tuning',99.4,100.5,g),
            (88,'Chromaharp wide turn',32.26,35.08,h),
            (88,'Chromaharp sustained partial modulation',170.56,173.86,None),
        ]):
            ax=axes[r,col]
            streams=[Stream(root/'replay/008',n,mode,offsets[n]),Stream(args.candidate,n,mode,offsets[n])]
            pivot=med(streams[0].hz[(streams[0].t>=a)&(streams[0].t<=b)&(streams[0].hz>0)])
            for j,s in enumerate(streams):
                keep=(s.t>=a)&(s.t<=b)
                hz=s.hz[keep];t=s.t[keep]
                y=np.where(hz>0,hz,np.nan) if r<2 else cent(hz,pivot)
                ax.plot(t,y,color=colors[j],linewidth=2.0 if j==0 else 1.45,
                        linestyle='-' if j==0 else '--',label=labels[j],zorder=3+j)
            if reference is not None:
                ax.scatter(*reference.T,c='#434b59',marker='o',s=11 if r==1 else 7,alpha=.8,
                           label='Acoustic estimate',zorder=2)
                ax.set_ylabel('Estimated frequency (Hz)')
            else:
                twin=ax.twinx();twin.plot(*beat.T,color='#8b929c',alpha=.35,linewidth=1.4)
                twin.set_ylabel('573 Hz band level (dBFS)',color='#707888',fontsize=9)
                twin.tick_params(axis='y',colors='#707888',labelsize=8)
                ax.set_zorder(twin.get_zorder()+1);ax.patch.set_visible(False)
                for t in valleys:
                    if a<=t<=b:ax.axvspan(t-.10,t+.10,color='#8b929c',alpha=.13,zorder=1)
                ax.set_ylabel('MONO deviation (cents)')
                s0,s1=streams
                m=(s0.t>=a)&(s0.t<=b)
                if np.array_equal(s0.hz[m],s1.hz[m]):
                    ax.text(.025,.94,'MONO traces coincide',transform=ax.transAxes,
                            fontsize=9,color='#25334f',va='top')
            ax.set_title(f'{title} · {mode.capitalize()}',loc='left',fontsize=12,fontweight='medium')
            ax.set_xlim(a,b)
            ax.grid(axis='both',color='#d5dce4',linewidth=.6,alpha=.65)
            ax.set_axisbelow(True)
            for k in ('top','right'):ax.spines[k].set_visible(False)
            ax.set_xlabel('Video clock (seconds)')
            if r==0 and col==0:ax.legend(loc='upper left',frameon=True,fontsize=9)
    fig.suptitle('Field replay — pitch movement and beat-like modulation',fontsize=17,fontweight='medium')
    args.out.parent.mkdir(exist_ok=True,parents=True)
    fig.savefig(args.out,dpi=160,facecolor='white')
    import matplotlib.pyplot as mp
    mp.close(fig)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,required=True)
    p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--label',default='v0.0.9')
    p.add_argument('--out',type=Path,required=True)
    render(p.parse_args())
