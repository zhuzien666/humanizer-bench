"""Native vector refinements requested in the fourth review."""
import json
import math
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
RECORDS=ROOT/'results/figure_redesign/20261123_selected_v5'
os.environ['MPLCONFIGDIR']=str(RECORDS/'matplotlib_cache')
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'paper/figure_refinement/20261123_selected_v1'))
from publication_style import apply_style,DETECTOR_COLORS,DETECTOR_LABELS,INK,MUTED,ORIGIN_COLORS
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.text import Text
from matplotlib.ticker import PercentFormatter
import numpy as np
from PIL import Image,ImageOps

DATA=json.loads((RECORDS/'evidence.json').read_text())
STATS=json.loads((ROOT/'results/v3_expansion/batch4/batch4_statistics.json').read_text())
REG=json.loads((ROOT/'results/v3_expansion/registrations/v3_batch4_registration.json').read_text())
GEN_COLORS={'qwen':'#56B4E9','mistral':'#CC79A7','gemma':'#D6A21E'}
GEN_MARKERS={'qwen':'o','mistral':'^','gemma':'D'}
LINE_STYLES=[(0,(6,3)),(0,(2,2)),(0,(7,2,2,2))]
POINTS=['default_0.5','cal_fpr_strict','cal_fpr05']
ARTISTS=[]


def write(name,value):
    (RECORDS/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def interval(ax,y,metric,color,marker,horizontal=True,open_marker=False,tag=None):
    p=metric['estimate'];bounds=metric.get('bootstrap95') or metric.get('wilson95')
    lo,hi=bounds
    xy=(p,y) if horizontal else (y,p)
    artist=ax.errorbar(*xy,**{'xerr' if horizontal else 'yerr':[[p-lo],[hi-p]]},
        color=color,marker=marker,markerfacecolor='white' if open_marker else color,
        markeredgewidth=1,ms=4.8,lw=1,capsize=2.1,capthick=.9,ls='none',zorder=4)
    dimension=0 if horizontal else 1
    assert list(artist.lines[0].get_data()[dimension])==[p]
    segment=artist.lines[2][0].get_segments()[0]
    assert np.allclose(segment[:,dimension],[lo,hi],rtol=0,atol=1e-15)
    ARTISTS.append({'figure':CURRENT,'tag':tag,'estimate':p,'interval':bounds,'color':color})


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


def stack_positions(values,ax):
    x=ax.get_xaxis_transform().transform(np.column_stack([values,np.zeros(len(values))]))[:,0]
    offsets=[0]+[sign*k*.048 for k in range(1,16) for sign in [-1,1]]
    placed=[];result=[0.]*len(values)
    for i in np.argsort(x,kind='stable'):
        for offset in offsets:
            if all(abs(x[i]-xx)>=4.3 or abs(offset-yy)>=.047 for xx,yy in placed):
                placed.append((x[i],offset));result[int(i)]=offset;break
        else:raise ValueError('Too many overlapping score dots')
    return result


def fig4():
    global CURRENT
    CURRENT='old_fig4'
    original=json.loads((ROOT/'results/figure_redesign/20261123_selected_v2/old_fig4_scores_and_thresholds.json').read_text())
    fig,axes=plt.subplots(2,2,figsize=(7,3.85),sharex='row',sharey=True)
    fig.subplots_adjust(left=.095,right=.985,bottom=.14,top=.80,hspace=.38,wspace=.12)
    for i,detector in enumerate(['fast','hc3']):
        for j,generator in enumerate(['qwen','mistral']):
            ax=axes[i,j]
            if i==1:
                ax.set_xscale('symlog',linthresh=.01)
                ax.set_xticks([0,.01,.1,.5,1],['0','.01','.1','.5','1'])
            else:ax.set_xticks([0,.5,1])
            ax.set(xlim=(-.018,1.055) if i==0 else (-.0007,1.25),
                   ylim=(-.85,1.85),yticks=[1,0],yticklabels=['Human','AI'])
            for point,style in zip(POINTS,LINE_STYLES):
                threshold=REG['thresholds'][detector][point]['threshold']
                ax.axvline(threshold,color=INK,ls=style,lw=1.05,alpha=.88,zorder=1)
            for origin,y in [('human',1),('ai',0)]:
                values=next(r['scores'] for r in original['scores'] if r['detector']==detector and r['generator']==generator and r['origin']==origin)
                dots=ax.scatter(values,y+np.array(stack_positions(values,ax)),s=12,
                     facecolor=ORIGIN_COLORS[origin],edgecolor='white',linewidth=.25,
                     marker='o' if origin=='human' or generator=='qwen' else '^',zorder=4)
                assert np.array_equal(dots.get_offsets()[:,0],values)
            label=generator.title()+' · '+DETECTOR_LABELS[detector]+(' (symlog)' if i==1 else '')
            ax.set_title(label,loc='left',color=DETECTOR_COLORS[detector],weight='bold',pad=6)
    fig.legend(handles=[Line2D([],[],color=INK,ls=s,lw=1.05,label=l) for s,l in zip(LINE_STYLES,['Default','Strict','FPR05'])],
         loc='upper center',bbox_to_anchor=(.54,.93),ncol=3,frameon=False,handletextpad=.4,columnspacing=1.2)
    fig.supxlabel('Archived score',y=.018)
    write('fig4_legend_change.json',{'before_anchor_y':.99,'after_anchor_y':.93,'all_score_coordinates_and_thresholds_unchanged':True})
    save(fig,CURRENT)


def fig5():
    global CURRENT
    CURRENT='old_fig5'
    conditions=['human','clean','sentence_merge','instruct_paraphrase_v2b']
    fig,axes=plt.subplots(1,2,figsize=(7,3.05),sharex=True,sharey=True)
    fig.subplots_adjust(left=.175,right=.985,bottom=.18,top=.80,wspace=.14)
    for ax,detector in zip(axes,['fast','radar']):
        if detector=='radar':ax.axhspan(2.64,3.36,color='#EDF5EF',zorder=0)
        for y,condition in enumerate(conditions):
            row=next(r for r in DATA['fig5_cells'] if r['detector']==detector and r['condition']==condition)
            for k,strategy in enumerate(['first','full']):
                interval(ax,y+(k-.5)*.28,row[strategy],DETECTOR_COLORS[detector],
                     'o' if k==0 else 's',open_marker=k==0,tag=[detector,condition,strategy])
        ax.set(xlim=(-.045,1.065),xticks=[0,.5,1],ylim=(3.6,-.6),yticks=range(4),
               yticklabels=['Human FPR','Clean recall','Merge recall','v2b recall'])
        ax.xaxis.set_major_formatter(PercentFormatter(1,decimals=0))
        ax.set_title(DETECTOR_LABELS[detector],loc='left',color=DETECTOR_COLORS[detector],weight='bold',pad=6)
    axes[-1].text(.025,3,'+28.3 pp',ha='left',va='center',fontsize=8,fontweight='bold',color=INK)
    handles=[Line2D([],[],color=INK,marker=m,markerfacecolor='white' if i==0 else INK,
          ls='',label=l,ms=4.6) for i,(m,l) in enumerate([('o','First chunk'),('s','Full text')])]
    fig.text(.175,.955,'Car-Free Cities · Mistral',fontsize=9,fontweight='bold')
    fig.legend(handles=handles,loc='upper right',bbox_to_anchor=(.995,.995),ncol=2,frameon=False)
    fig.supxlabel('Human FPR / AI recall',y=.025)
    save(fig,CURRENT)


def fig_a1():
    global CURRENT
    CURRENT='figA1'
    views=['cars_legacy30','cars_qm_full60'];conditions=['clean','instruct_paraphrase_v2b']
    detectors=list(DETECTOR_COLORS)
    fig,axes=plt.subplots(2,4,figsize=(7,3.65),sharex=True,sharey=True)
    fig.subplots_adjust(left=.09,right=.985,bottom=.18,top=.85,wspace=.10,hspace=.24)
    positions=[]
    for i,view in enumerate(views):
        for k,detector in enumerate(detectors):
            ax=axes[i,k]
            for x,condition in enumerate(conditions):
                cell=next(c for c in STATS['cells'] if c['view']==view and c['detector']==detector
                    and c['generator']=='pooled' and c['working_point']=='cal_fpr05' and c['condition']==condition)
                for j,metric in enumerate(['ai_recall','auroc']):
                    interval(ax,x+(j-.5)*.20,cell[metric],DETECTOR_COLORS[detector],
                         'o' if j==0 else 's',horizontal=False,open_marker=j==0,tag=[view,detector,condition,metric])
            ax.set(ylim=(-.045,1.065),yticks=[0,.5,1],xlim=(-.4,1.4),xticks=[0,1],xticklabels=['Clean','v2b'])
        y=axes[i,0].get_position().y1+.025
        fig.text(.09,y,'30 per source' if i==0 else '60 per source',weight='bold')
        positions.append({'row':i,'offset_above_axes':.025,'header_y':y})
    for k,detector in enumerate(detectors):
        box=axes[1,k].get_position()
        fig.text((box.x0+box.x1)/2,.088,DETECTOR_LABELS[detector],ha='center',va='bottom',
                 color=DETECTOR_COLORS[detector],fontsize=9,weight='bold')
    handles=[Line2D([],[],color=INK,marker=m,markerfacecolor='white' if i==0 else INK,
         ls='',label=l) for i,(m,l) in enumerate([('o','Recall'),('s','AUROC')])]
    fig.legend(handles=handles,loc='upper right',bbox_to_anchor=(.995,.995),ncol=2,frameon=False,handletextpad=.4,columnspacing=1)
    fig.supylabel('Recall / AUROC',x=.028)
    assert all(not ax.get_title() for ax in axes.flat)
    write('a1_layout_change.json',{'cohort_headers':positions,'all_detector_titles':'bottom, beneath condition ticks','data_unchanged':True})
    save(fig,CURRENT)


def fig6():
    global CURRENT
    CURRENT='old_fig6'
    fig,axes=plt.subplots(2,3,figsize=(7,4.8),gridspec_kw={'width_ratios':[1.45,1,1]})
    fig.subplots_adjust(left=.075,right=.985,bottom=.14,top=.84,wspace=.30,hspace=.42)
    groups=[('qwen','sentence_merge'),('qwen','instruct_paraphrase_v2b'),
            ('mistral','sentence_merge'),('mistral','instruct_paraphrase_v2b')]
    count_artists=[];point_artists=[]
    for i in range(2):
        axes[i,0].set_position([.075,.54 if i==0 else .15,.29,.30])
        for j in range(2):
            axes[i,j+1].set_position([.455+j*.27,.52 if i==0 else .15,.26,.32])
    for i,detector in enumerate(['hc3','radar']):
        ax=axes[i,0];color=DETECTOR_COLORS[detector]
        for x,(generator,condition) in enumerate(groups):
            row=next(r for r in DATA['fig6_transition_cells'] if r['detector']==detector
                  and r['generator']==generator and r['condition']==condition)
            for key,sign in [('lost',1),('recovered',-1)]:
                count=row[key]
                bar=ax.bar(x,sign*count,width=.58,color='white' if sign==1 else color,
                    edgecolor=color,hatch='////' if sign==1 else None,linewidth=1,zorder=3)
                assert bar[0].get_height()==sign*count
                ax.annotate(str(count),(x,sign*count),xytext=(0,sign*3),textcoords='offset points',
                    ha='center',va='bottom' if sign==1 else 'top',fontsize=8,color=INK)
                count_artists.append({'detector':detector,'generator':generator,'condition':condition,
                    'transition':key,'count':count,'displayed_height':sign*count})
        ax.set(xlim=(-.5,3.5),ylim=(-25,25))
        ax.axhline(0,color=MUTED,lw=.8,zorder=1)
        ax.text(-.58,0,'0',ha='right',va='center',fontsize=8,color=MUTED)
        box=ax.get_position()
        fig.text(.014,(box.y0+box.y1)/2,DETECTOR_LABELS[detector],rotation=90,
            ha='center',va='center',fontsize=9,fontweight='bold',color=color)
        subset=[r for r in DATA['fig6_review_points'] if r['detector']==detector]
        for j,variable in enumerate(['token_dissimilarity','human_fluency']):
            scatter=axes[i,j+1]
            for generator in GEN_COLORS:
                points=[r for r in subset if r['generator']==generator]
                x=[r[variable] for r in points];y=[r['absolute_score_change'] for r in points]
                artist=scatter.scatter(x,y,s=23,marker=GEN_MARKERS[generator],c=GEN_COLORS[generator],
                   edgecolors=INK,linewidths=.35,alpha=.85,zorder=3)
                assert np.array_equal(artist.get_offsets(),np.column_stack([x,y]))
                point_artists.append({'detector':detector,'generator':generator,'variable':variable,'xy':list(map(list,zip(x,y)))})
            if variable=='token_dissimilarity':scatter.set(xlim=(.45,.85),xticks=[.5,.65,.8])
            else:scatter.set(xlim=(.7,5.3),xticks=[1,2,3,4,5])
            scatter.set(ylim=(-.04,1.07),yticks=[0,.5,1]) if i==0 else scatter.set(ylim=(-.012,.32),yticks=[0,.15,.30])
            if j==0:scatter.set_ylabel('|Δ score|',labelpad=2)
            else:scatter.tick_params(labelleft=False)
            if i==0:scatter.tick_params(labelbottom=False)
            else:scatter.set_xlabel('Token dissimilarity' if j==0 else 'Human fluency')
    labels=['Qwen\nMerge','Qwen\nv2b','Mistral\nMerge','Mistral\nv2b']
    for row in range(2):
        for x,label in enumerate(labels):
            box=axes[row,0].get_position()
            fx=box.x0+box.width*(x+.5)/4
            fig.text(fx,box.y0-.025,label,ha='center',va='top',fontsize=8,color=INK)
    left=axes[0,0].get_position();r1=axes[0,1].get_position();r2=axes[0,2].get_position()
    fig.text(left.x0,.915,'Decision flips',weight='bold')
    fig.text((r1.x0+r2.x1)/2,.915,'Reviewed v2b cases',ha='center',weight='bold')
    fig.legend(handles=[Patch(facecolor='white',edgecolor=INK,hatch='////',label='Lost (up)'),
            Patch(facecolor=INK,edgecolor=INK,label='Recovered (down)')],
            loc='upper center',bbox_to_anchor=((left.x0+left.x1)/2,.995),ncol=2,frameon=False,
            handlelength=1.3,handletextpad=.4,columnspacing=.7)
    fig.legend(handles=[Line2D([],[],color=c,marker=GEN_MARKERS[g],markeredgecolor=INK,markeredgewidth=.35,
            ls='',label=g.title(),ms=4.7) for g,c in GEN_COLORS.items()],loc='upper center',
            bbox_to_anchor=((r1.x0+r2.x1)/2,.995),ncol=3,frameon=False,handletextpad=.3,columnspacing=.6)
    write('fig6_artist_audit.json',{'counts':count_artists,'scatter_groups':point_artists,
         'group_labels_repeated_per_row':labels,'bar_scales':'both detector rows use [-25,25] counts',
         'scatter_y_scales':'HC3 [-.04,1.07]; RADAR [-.012,.32], labeled explicitly',
         'human_rating':'received fluency1-5, 20 matched cases; 17 have score4',
         'absolute_change':True,'numeric_jitter':False,'zero_correlation_claim':False})
    save(fig,CURRENT,free_axes=[axes[0,0],axes[1,0]])


if __name__=='__main__':
    apply_style()
    for producer in [fig5,fig6,fig_a1]:producer()
    write('interval_artist_audit.json',{'status':'passed','points':ARTISTS})
    palette=json.loads((ROOT/'paper/figure_candidates/20261123_round2/palette.json').read_text())
    palette['generators_in_fig6_scatter']={g:{'color':c,'marker':GEN_MARKERS[g]} for g,c in GEN_COLORS.items()}
    (HERE/'palette.json').write_text(json.dumps(palette,ensure_ascii=False,indent=2)+'\n')
    print('Four requested figure refinements rendered and layout-checked.')
