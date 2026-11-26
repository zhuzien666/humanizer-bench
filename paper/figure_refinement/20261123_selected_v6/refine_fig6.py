"""Native vector refinements requested in the fourth review."""
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
RECORDS=ROOT/'results/figure_redesign/20261123_selected_v6'
os.environ['MPLCONFIGDIR']=str(RECORDS/'matplotlib_cache')
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'paper/figure_refinement/20261123_selected_v1'))
from publication_style import apply_style,DETECTOR_COLORS,DETECTOR_LABELS,INK,MUTED
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.text import Text
import numpy as np
from PIL import Image,ImageOps

DATA=json.loads((ROOT/'results/figure_redesign/20261123_selected_v5/evidence.json').read_text())
GEN_COLORS={'qwen':'#56B4E9','mistral':'#CC79A7','gemma':'#D6A21E'}
GEN_MARKERS={'qwen':'o','mistral':'^','gemma':'D'}
def write(name,value):
    (RECORDS/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def save(fig,name,free_axes=()):
    folder=HERE/name;folder.mkdir(exist_ok=True)
    for ax in fig.axes:
        ax.grid(False,which='both')
        if ax in free_axes:
            ax.set_xticks([]);ax.set_yticks([]);ax.set_axis_off()
        else:
            ax.tick_params(direction='in',top=True,right=True,pad=4)
            for spine in ax.spines.values():spine.set_visible(True);spine.set_linewidth(1.1)
            assert all(s.get_visible() and s.get_linewidth()==1.1 for s in ax.spines.values())
        assert not any(l.get_visible() for l in ax.get_xgridlines()+ax.get_ygridlines())
    fig.canvas.draw();renderer=fig.canvas.get_renderer();texts=[]
    for text in fig.findobj(Text):
        if not(text.get_visible() and text.get_text()):continue
        box=text.get_window_extent(renderer)
        assert text.get_fontsize()>=8,(name,text.get_text(),text.get_fontsize())
        assert box.x0>=-.8 and box.y0>=-.8 and box.x1<=fig.bbox.x1+.8 and box.y1<=fig.bbox.y1+.8,(name,text.get_text(),'clipping')
        texts.append((text.get_text(),box))
    for i,(label,box) in enumerate(texts):
        for other,otherbox in texts[i+1:]:
            common=box.intersection(box,otherbox)
            assert common is None or common.width<=1 or common.height<=1,(name,'overlap',label,other)
    sys.path.insert(0,'/Users/zienzhu/.codex/skills/scipilot-figure-skill/scripts')
    from visual_qa import audit_layout
    issues=audit_layout(fig);assert not issues,(name,issues)
    for extension in ['png','pdf','svg']:fig.savefig(folder/f'fig.{extension}',dpi=300,facecolor='white')
    with Image.open(folder/'fig.png') as image:ImageOps.grayscale(image).save(folder/'grayscale.png',dpi=(300,300))
    write(name+'_layout_audit.json',{'status':'passed','minimum_font_pt':8,'clipped_text':[],'text_overlaps':[],
         'grid':False,'axes_without_frames_or_ticks':len(free_axes),'remaining_axes_frame_pt':1.1,
         'width_inches':float(fig.get_figwidth()),'height_inches':float(fig.get_figheight())})
    plt.close(fig)


def fig6():
    global CURRENT
    CURRENT='old_fig6'
    fig,axes=plt.subplots(2,2,figsize=(5.8,4.65),sharex='col')
    fig.subplots_adjust(left=.14,right=.985,bottom=.14,top=.84,wspace=.045,hspace=.15)
    points_audit=[]
    for i,detector in enumerate(['hc3','radar']):
        subset=[r for r in DATA['fig6_review_points'] if r['detector']==detector]
        for j,variable in enumerate(['token_dissimilarity','human_fluency']):
            ax=axes[i,j]
            for generator in GEN_COLORS:
                points=[r for r in subset if r['generator']==generator]
                x=[r[variable] for r in points];y=[r['absolute_score_change'] for r in points]
                dots=ax.scatter(x,y,s=23,marker=GEN_MARKERS[generator],c=GEN_COLORS[generator],
                    edgecolors=INK,linewidths=.35,alpha=.85,zorder=3)
                assert np.array_equal(dots.get_offsets(),np.column_stack([x,y]))
                points_audit.append({'detector':detector,'generator':generator,'variable':variable,'xy':list(map(list,zip(x,y)))})
            if j==0:
                ax.set(xlim=(.45,.85),xticks=[.5,.65,.8])
                ax.set_ylabel('|Δ score|',labelpad=3)
            else:
                ax.set(xlim=(.7,5.3),xticks=[1,2,3,4,5]);ax.tick_params(labelleft=False)
            ax.set(ylim=(-.04,1.07),yticks=[0,.5,1]) if i==0 else ax.set(ylim=(-.012,.32),yticks=[0,.15,.30])
            if i==0:ax.tick_params(labelbottom=False)
            else:ax.set_xlabel('Token dissimilarity' if j==0 else 'Human fluency')
        box=axes[i,0].get_position()
        fig.text(.018,(box.y0+box.y1)/2,DETECTOR_LABELS[detector],rotation=90,
            ha='center',va='center',fontsize=10,fontweight='bold',color=DETECTOR_COLORS[detector])
    fig.text(.5625,.867,'Reviewed v2b cases',ha='center',va='bottom',fontsize=12,fontweight='bold')
    fig.legend(handles=[Line2D([],[],color=c,marker=GEN_MARKERS[g],markeredgecolor=INK,markeredgewidth=.35,
        ls='',label=g.title(),ms=4.7) for g,c in GEN_COLORS.items()],loc='upper center',
        bbox_to_anchor=(.5625,1.0),ncol=3,frameon=False,handletextpad=.3,columnspacing=.8)
    write('fig6_artist_audit.json',{'scatter_groups':points_audit,'count_panels_removed':True,
        'title_font_pt':12,'title_bottom':.867,'top_panel_edge':.84,
        'human_rating':'received fluency1-5, 20 matched cases; 17 have score4',
        'absolute_change':True,'numeric_jitter':False,'zero_correlation_claim':False})
    save(fig,CURRENT)


if __name__=='__main__':
    apply_style();fig6()
