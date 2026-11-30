import csv
import numpy as np
from scipy.stats import t
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab import rl_config
rl_config.invariant=1

def write_report(results,summary,p,policies,n,totals,frontier):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from reportlab.platypus import Image
    from datetime import date
    doc=SimpleDocTemplate('SEEM3410_Final_Report.pdf',pagesize=A4,leftMargin=72,rightMargin=72,topMargin=72,bottomMargin=72)
    content=[]
    def para(s,size=11,bold=False):
        content.append(Paragraph(s,ParagraphStyle('body',fontName='Times-Bold' if bold else 'Times-Roman',fontSize=size,alignment=0 if bold else 4,leading=size*1.38,spaceAfter=8,textColor=colors.black)))
    section=0
    def title(s):
        nonlocal section
        section+=1
        para(f'{section}. {s}',14,True)
    def table(headers,rows,widths):
        def cell(s,b): return Paragraph(str(s),ParagraphStyle('cell',fontName='Times-Bold' if b else 'Times-Roman',fontSize=11,leading=14,textColor=colors.black))
        data=[[cell(x,i==0) for x in row] for i,row in enumerate([headers]+rows)]
        tb=Table(data,colWidths=[w*433/472 for w in widths])
        tb.setStyle(TableStyle([('LINEBELOW',(0,0),(-1,0),0.8,colors.black),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.white]),('VALIGN',(0,0),(-1,-1),'TOP')]))
        content.extend([tb,Spacer(1,10)])
    page=lambda:content.append(PageBreak())
    v=results['Reference']; m=v.mean(0); base,adapt,d,lo,hi,gap=summary(v)
    para('Scheduled and queue-triggered staffing at Shenzhen Bay Control Point: a paired discrete-event simulation',20,True)
    para('CHAN Chun Kit (1155214650) and CHEN Shu Lui (1155213983)')
    para('SEEM3410 System Modeling and Simulation',11,True)
    para('Executive summary',14,True)
    para(f'This study evaluates whether a queue-triggered deployment can reduce passenger waiting at comparable staffing. We compared a scheduled reserve request at minute 45 with a request when six passengers were waiting in a two-hour manual-clearance session at Shenzhen Bay. Both rules had a 48-minute reserve allowance. The October 2026 records cover {totals.sum():,} departures over 31 days. Hourly queue entries and the share requiring manual clearance were modeled assumptions.')
    para(f'Across {n} paired simulation days, mean waiting was {base:.2f} minutes under scheduled opening and {adapt:.2f} minutes under the queue rule. The queue rule used {abs(gap)*60:.1f} fewer paid officer-minutes per session. Its estimated waiting-time benefit was {-d:.2f} minutes, with a 95% interval ranging from a saving of {-lo:.2f} minutes to an increase of {hi:.2f} minutes. The interval supports retaining scheduled deployment as the reference pending observations of hourly manual arrivals and deployment times.')
    title('Introduction')
    para('The decision is whether information about the current queue improves the timing of a reserve deployment under a common staffing allowance. Following the reporting approach of Monks et al. [6], we specify the input evidence, event logic, verification cases and replication design.')
    para('A supervisor can commit a reserve officer to a scheduled interval or wait for the manual queue to build. We study one two-hour departure session on the Hong Kong side. Each passenger joins one shared line, receives uninterrupted service at one staffed counter and exits. Travel, security, electronic gates and Mainland clearance lie outside the model. Pooling, staffing, available reserve officers and the fixed schedule are reference assumptions.')
    page();title('Data and study setting')
    mask=np.array([date.fromisoformat(r['date']).weekday()>=5 for r in csv.DictReader(open('departures.csv'))])
    para(f'We extracted the Shenzhen Bay departure Total from the Immigration Department daily traffic CSV for 1–31 October 2026 [1]. The 31 dates total {totals.sum():,} departures. No category sums, interpolation or removal of high-volume days were needed. Weekdays averaged {totals[~mask].mean():,.0f} departures ({sum(~mask)} days) and weekends {totals[mask].mean():,.0f} ({sum(mask)} days). Sampling dates uniformly preserves this observed day-type mix. This single month limits seasonal coverage.')
    para('The observed count includes all departure channels. Converting it into arrivals at manual counters requires two unmeasured shares. Peak timing, processing speed and deployment time are also unobserved. The recommendation therefore concerns a modeled session and requires local validation.')
    para('Hourly demand. The DATA.GOV.HK daily traffic file [1] records date, control point, direction and passenger categories. The separate 15-minute feed reports waiting conditions [2]. We located no October hourly count series for Shenzhen Bay departures. Even an hourly completion count would need validation as a proxy for entries to the manual queue.')
    para('Installed facilities. Immigration Department reported “39 in the departure hall” for multi-purpose e-Channels in 2024 [3]. Its opening-year briefing recorded “38 traditional counters” across the passenger hall in 2007 [4]. The July 2026 update reports 34 arrival e-Channels [5]. October manual departure staffing remains unverified. The modeled two base officers and one reserve represent a hypothetical deployment.')
    para('Model inputs',12,True)
    para('Table 1. Demand, service and staffing inputs.',11,True)
    table(['Input / evidence','Rule and units','Reason or interpretation'],[
    ['Daily departures [1]','Empirical draw from 31 totals',f'Observed range {min(totals):,}–{max(totals):,} trips/day.'],
    ['Session and manual shares · assumed','10% of daily trips in session, 5.5% manual','Binomial thinning with product probability 0.0055. Independent passenger eligibility.'],
    ['Arrival times · synthetic','48% chance of a 30-min burst, otherwise uniform over 120 min','Burst midpoint uniform over minutes 40–80. Shared midpoint creates day-level dependence.'],
    ['Service · assumed','Triangular (0.25, 0.55, 1.25) min','Minimum, mode and maximum give variable positive durations with an explicit upper bound. Independent of arrival.'],
    ['Staffing · assumed','2 base, 1 reserve, 48 paid reserve-min/session','Base staff remain during drain. Deployment takes 3 paid minutes.'],
    ['Control · assumed','Review each minute, minimum open 12 min, close threshold 0','Opening threshold tuned on pilot days. Reserve can reopen within remaining allowance.']
    ],[116,155,201])
    para('Each replication samples one date and one peak midpoint. After drawing the manual count, we sort the sampled arrival times and assign each passenger a service duration. The three service parameters and the arrival mixture describe test conditions. Neither distribution was fitted to passenger records.')
    title('Event logic and verification')
    para('Start empty at minute zero with both baseline counters open and the reserve off. At an event time, process all completions, then completed activations, then arrivals in roster order, then the minute review. Dispatch once after the batch. Each idle eligible counter takes the oldest waiting passenger and schedules a completion. Base counters have priority when several counters are idle.')
    para('The fixed policy requests one opening at its preset minute. The adaptive policy examines the queue before dispatch. A request starts a paid activation that cannot be duplicated or cancelled. Once open, the reserve accepts work until a review orders closure. The adaptive policy can close when the queue is empty after its minimum duration. A closing officer finishes the current passenger and takes no new work.')
    para('Both rules enforce the same hard discretionary allowance. A request requires enough minutes for activation, the minimum opening, one review interval and a two-minute service guard. At each review, stop assigning reserve work when another review interval plus that guard would exceed the balance. The guard covers the longest modeled service even under stress. Only elapsed paid time is charged. No new request may put the minimum opening past the session boundary.')
    para('Stop arrivals and order reserve closure at minute 120. Drain all passengers. The two base officers are paid through the later of minute 120 and the final completion. The nominal staffing allowance is 240 base minutes plus 48 reserve minutes. Mandatory base overtime is charged separately to actual hours and can exceed the nominal allowance. This models a discretionary budget with a duty to clear the queue.')
    para('A terminating session has no warm-up deletion. Wait is service start minus arrival. We calculate mean and 90th-percentile wait within each day, utilization as service minutes divided by all paid minutes, and staffing as paid minutes divided by 60. Reported policy means weight each simulated day equally.')
    para('Hand check: ten passengers arrive at minutes 0,0,1,1,2,2,3,3,4,4 and each needs two minutes. Requesting the reserve at minute 1 produces starts 0,0,2,2,4,4,4,6,6,6 and consumes 46 reserve minutes including activation. A separate three-passenger tie at 45.9 keeps the closing reserve paid through 47.9. The run checks both traces, completion counts, FCFS order and the allowance. Three server slots bound capacity by construction.')
    page();title('Paired experiment')
    para('Pilot seeds 100–123 compare three scheduled request times and three queue thresholds. Choose the fixed schedule with the shortest pilot mean wait, then the fastest adaptive rule within 0.20 total counter-hours of it on average. We set this operational tolerance at 12 paid officer-minutes over a two-hour session. It allows modest differences, so we also report their direction and magnitude.')
    para('Table 2. Policy calibration on 24 pilot days.',11,True)
    table(['Pilot rule','Mean wait (min)','Actual hours'],[[name,f'{w:.2f}',f'{h:.2f}'] for name,w,h in zip(['Fixed 25','Fixed 35','Fixed 45','Queue 3','Queue 6','Queue 9'],p[:,:,0].mean(0),p[:,:,3].mean(0))],[208,138,126])
    para(f'The selected rules request at minute {policies[0]["fixed_start"]} or at {policies[1]["threshold"]} waiting. Each fresh seed generates one roster used unchanged by both rules. Across days draws are independent. For the primary contrast, the pilot paired standard deviation was {(p[:,4,0]-p[:,2,0]).std(ddof=1):.2f} min. We used the larger of 60 days and the rounded-up squared ratio of the pilot t critical value times this deviation to a target half-width of 0.40 min. This yielded {n} evaluation days starting at seed 10000.')
    para('Intervals use the mean daily adaptive-minus-fixed difference plus or minus the two-sided 97.5th percentile of Student’s t times its standard error. A negative waiting difference favors the queue rule. These intervals quantify simulation variability conditional on the inputs. The sensitivity scenarios are exploratory comparisons.')
    title('Reference results')
    para('Table 3. Outcomes on independent evaluation days.',11,True)
    table(['Daily measure','Fixed 45','Queue 6'],[[label,f'{m[0,i]:.2f}',f'{m[1,i]:.2f}'] for i,label in enumerate(['Mean wait (min)','90th-percentile wait (min)','Paid utilization (%)','Actual counter-hours','Reserve paid minutes'])],[240,116,116])
    page();title('Sensitivity analysis')
    para(f'The reference staffing difference was {gap:.3f} counter-hours per session. The adaptive rule served the same roster with slightly fewer paid hours on average. Among days with an opening, its first reserve became available at minute {np.nanmean(v[:,1,5]):.1f} on average, versus {np.nanmean(v[:,0,5]):.1f} on scheduled days. A queue trigger can shift the reserve interval toward congestion, although waiting accumulates during activation.')
    para('Table 4. Paired effects under alternative assumptions.',11,True)
    table(['One change at a time','Fixed / queue mean (min)','Difference [95% CI], min','Hours gap'],[[name,f'{a:.2f} / {b:.2f}',f'{delta:+.2f} [{l:+.2f}, {h:+.2f}]',f'{g:+.3f}'] for name,val in results.items() for a,b,delta,l,h,g in [summary(val)]],[132,106,158,76])
    para('Reducing burst membership to 25% shifts the point estimate toward scheduling. Higher manual share and slower service also favor scheduling on the point estimates. Every paired interval includes zero. The reference interval has a half-width of 0.57 minutes, wider than the pilot target.')
    para('All five comparisons meet the staffing tolerance. We reran both selected rules with reserve budgets of 32, 40, 48, 56 and 64 minutes. The plot compares mean waits at achieved hours. Lines connect adjacent budget settings. Within overlapping hours, compare vertically at the same staffing level. Interpolation is descriptive and has no paired confidence interval.')
    plt.rcParams.update({"font.size":11})
    fig,ax=plt.subplots(figsize=(6.2,2.55))
    for j,label in enumerate(['Scheduled','Queue-triggered']):
        ax.plot([x[:,j,3].mean() for _,x in frontier],[x[:,j,0].mean() for _,x in frontier],'o-',label=label)
    ax.set(xlabel='Actual counter-hours per session',ylabel='Mean wait (min)');ax.legend();fig.tight_layout();fig.savefig('staffing.png',dpi=180);plt.close(fig)
    content.append(Image('staffing.png',width=430,height=177))
    para('Figure 1. Waiting time and realized staffing under diffuse demand.',11,True)
    page();title('Discussion and limitations')
    y=np.array([[x[:,j,0].mean() for _,x in frontier] for j in range(2)])
    x=np.array([[x[:,j,3].mean() for _,x in frontier] for j in range(2)])
    midpoint=(max(x.min(1))+min(x.max(1)))/2
    estimates=[np.interp(midpoint,x[j,np.argsort(x[j])],y[j,np.argsort(x[j])]) for j in range(2)]
    para(f'At {midpoint:.2f} counter-hours in the diffuse scenario, interpolation gives {estimates[0]:.2f} minutes for scheduled opening and {estimates[1]:.2f} for queue-triggered opening. This descriptive comparison uses the achieved hours of each policy.')
    para('Model credibility depends most on the demand profile and the time required to deploy an officer. Observing queue entries, service starts and completions over multiple weekday and weekend sessions would test the shared-line assumption and permit direct comparison with the model’s wait distribution. Recording reserve requests, readiness and release would establish whether the modeled paid interval matches staffing practice.')
    para('References',13,True)
    para('[1] Hong Kong Immigration Department. Statistics on Daily Passenger Traffic, English CSV. DATA.GOV.HK, dataset hk-immd-set5-statistics-daily-passenger-traffic. October 2026 Shenzhen Bay departure rows are bundled with the code. <link href="https://data.gov.hk/en-data/dataset/hk-immd-set5-statistics-daily-passenger-traffic" color="blue">Open dataset and metadata</link>.')
    para('[2] Immigration Department. <link href="https://data.gov.hk/en-data/dataset/hk-immd-set28-land-boundary-control-points-waiting-time">Land Boundary Control Points Waiting Time</link>. [3] Immigration Department. <link href="https://www.immd.gov.hk/publications/a_report_2024/en/chapter3.html">Annual Report 2024, Control Branch</link>. [4] HKSAR Government. <link href="https://www.info.gov.hk/gia/general/200801/28/P200801280275.htm">Immigration Department year-end briefing 2007</link>. [5] HKSAR Government. <link href="https://www.info.gov.hk/gia/general/202607/08/P2026070800352.htm">LCQ15, 8 July 2026</link>.')
    para('[6] Monks T, Currie CSM, Onggo BS, Robinson S, Kunc M, Taylor SJE. Strengthening the reporting of empirical simulation studies: Introducing the STRESS guidelines. <i>Journal of Simulation</i>. 2019, 13(1), 55–67. <link href="https://doi.org/10.1080/17477778.2018.1442155">doi:10.1080/17477778.2018.1442155</link>.')
    title('Policy brief')
    para(f'Retain a scheduled reserve request at minute 45 as the reference for this two-hour session. Across {n} paired simulation days, asking for a reserve officer when six passengers were waiting reduced estimated mean waiting by {-d:.2f} minutes ({-100*d/base:.1f}%). The paired 95% interval ranges from a saving of {-lo:.2f} minutes to an increase of {hi:.2f} minutes. Both policies stayed within the same reserve allowance, and the queue policy used {abs(gap)*60:.1f} fewer paid officer-minutes on average. The evidence gives little reason to change staffing practice on this estimate alone. Collect hourly counts of passengers entering the manual queue, the number of staffed counters, and the time from an opening request to the first passenger served. Include busy holiday sessions as well as ordinary weekdays and weekends. The October records establish daily departures across all channels. Measuring how many passengers reach the manual queue and when they arrive will allow a more informative comparison before a live trial.')
    def footer(c,d):
        c.setFont('Times-Roman',11);c.drawRightString(A4[0]-60,59,str(d.page))
    doc.title='Improving Immigration Counter Allocation at Shenzhen Bay Control Point'
    doc.build(content,onFirstPage=footer,onLaterPages=footer)
