"""Reproduce the October 2026 report with the additional paired analyses."""
import csv
from datetime import date
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import t, ttest_rel
from docx import Document
from docx.shared import Cm, Pt
import model
import run

doc=Document('base.docx')
def anchor(prefix):
    return next(p for p in doc.paragraphs if p.text.startswith(prefix))
def insert(prefix, text):
    return anchor(prefix).insert_paragraph_before(text)
def heading(prefix,text):
    p=insert(prefix,text)
    p.runs[0].bold=True
    p.paragraph_format.keep_with_next=True
def table(prefix, rows):
    tb=doc.add_table(rows=0,cols=len(rows[0]))
    tb.style='Table Grid'
    for i,row in enumerate(rows):
        cells=tb.add_row().cells
        for cell,val in zip(cells,row):
            p=cell.paragraphs[0]
            p.add_run(str(val)).bold=i==0
            p.paragraph_format.space_after=Pt(2)
    anchor(prefix)._p.addprevious(tb._tbl)
def interval(x):
    gap=t.ppf(.975,len(x)-1)*np.std(x,ddof=1)/np.sqrt(len(x))
    return f'{np.mean(x):+.2f} [{np.mean(x)-gap:+.2f}, {np.mean(x)+gap:+.2f}]'

groups=[[],[]]
for r in csv.DictReader(open('departures.csv')):
    day=date.fromisoformat(r['date'])
    groups[int(day.weekday()>=5 or day.day in (1,19))].append(int(r['departures']))
p=anchor('We extracted')
p.text='We extracted all 31 Shenzhen Bay departure totals for October 2026 from the Immigration Department CSV [1], retaining all 2,348,362 trips. National Day (1 October) and the holiday following Chung Yeung Festival (19 October) were grouped with weekends [7]. Ordinary weekdays averaged {:,.0f} departures (n = {}, sample SD {:,.0f}); weekends and public holidays averaged {:,.0f} (n = {}, SD {:,.0f}). The simulation draws dates uniformly from the empirical month, preserving the frequency and variability of both groups.'.format(*[v for g in groups for v in (np.mean(g),len(g),np.std(g,ddof=1))])
insert('Start empty','Implementation. Python’s heapq schedules events in time order, and a deque holds waiting passengers in arrival order. The reserve moves from off to activating, open and, when needed, closing. An officer in the closing state finishes the current service before release. The six-person trigger counts passengers waiting before dispatch at a minute review.')
# Integrate Q(t) independently from a merged stream of queue entries and service starts.
curves=[[],[]]
grid=np.arange(121)
for seed in range(10000,10000+run.n):
    a,s=model.roster(seed,run.totals)
    for j,policy in enumerate(run.policies):
        metrics,starts,end=model.simulate(a,s,trace=True,**policy)
        times=np.unique(np.r_[0,a,starts,end])
        def waiting(at):
            return np.searchsorted(a,at,'right')-np.searchsorted(starts,at,'right')
        area=np.dot(waiting(times[:-1]),np.diff(times))
        assert np.isclose(area,len(a)*metrics[0])
        curves[j].append(waiting(grid))
insert('4. Paired','Queue-accounting check. For every reference roster under both policies, we reconstructed the queue from arrival and service-start events. The area under the waiting-queue trajectory equaled the sum of individual waits within numerical precision. Dividing by elapsed time gives the finite-session Little’s law identity. This verifies queue accounting; empirical validation requires observations of actual waits.')
v=run.results['Reference'];m=v.mean(0)
insert('6. Sensitivity',f'Resource and tail-wait comparison. Actual staffing differed by {100*(m[1,3]/m[0,3]-1):+.2f}% relative to the fixed policy. The paired mean-wait test gave p = {ttest_rel(v[:,1,0],v[:,0,0]).pvalue:.3f}. For the daily 90th-percentile wait, the queue-minus-fixed difference was {interval(v[:,1,1]-v[:,0,1])} minutes (95% interval), p = {ttest_rel(v[:,1,1],v[:,0,1]).pvalue:.3f}. Both tests use days as independent units.')
fig,ax=plt.subplots(figsize=(6.2,2.35))
for label,c in zip(['Fixed schedule','Queue trigger'],curves):
    ax.plot(grid,np.mean(c,axis=0),label=label)
ax.set(xlabel='Minute since session start',ylabel='Passengers waiting',xlim=(0,120))
ax.legend(frameon=False);fig.tight_layout();fig.savefig('queue_profile.png',dpi=180);plt.close(fig)
p=insert('6. Sensitivity','');p.add_run().add_picture('queue_profile.png',width=Cm(15));p.paragraph_format.keep_with_next=True
insert('6. Sensitivity','Figure 2. Simulated queue length at each minute, averaged over 60 paired sessions. Sampling stops at minute 120 for this figure; reported passenger waits include the subsequent drain.')
rows=[['Scenario','Wait Δ [95% CI]','Paid Δ [95% CI]','Reserve / OT Δ','Pairs >12*']]
def staffrow(name,data,base=2):
    wait=np.diff(data[:,:,0],axis=1).ravel()
    pay=60*np.diff(data[:,:,3],axis=1).ravel()
    reserve=np.diff(data[:,:,4],axis=1).ravel()
    return [name,interval(wait),interval(pay),f'{reserve.mean():+.2f} / {(pay-reserve).mean():+.2f}',f'{sum(abs(pay)>12)}/{len(pay)}']

configs=[(f'Delay {delay} min',delay,.055,6,12) for delay in (2,5,10,15)]+[('Manual demand +10%',3,.0605,6,12),('Manual demand +20%',3,.066,6,12),('Threshold 5 / hold 15',3,.055,5,15),('Threshold 15 / hold 30',3,.055,15,30)]
with open('supplement.csv','w') as out:
    writer=csv.writer(out);writer.writerow(['scenario','seed','fixed_wait_min','queue_wait_min','fixed_hours','queue_hours'])
    for name,delay,share,threshold,hold in configs:
        model.MIN_OPEN=hold
        try:
            data=run.experiment(range(10000,10000+run.n),[run.policies[0],dict(threshold=threshold)],delay=delay,share=share)
        finally:
            model.MIN_OPEN=12
        for i,r in enumerate(data):writer.writerow([name,10000+i,*r[:,0],*r[:,3]])
        rows.append(staffrow(name,data))
for name,base,inputs in [('Three base + one reserve',3,{}),('Lower manual share (4.4%)',2,{'share':.044}),('Intermediate burst (36%)',2,{'peak':.36}),('Service time -20%',2,{'speed':.8})]:
    model.BASE=base
    try: data=run.experiment(range(10000,10000+run.n),run.policies,**inputs)
    finally: model.BASE=2
    rows.append(staffrow(name,data))
heading('7. Discussion','Table 5. Paired waiting and staffing effects in 60 exploratory sessions.')
table('7. Discussion',rows)
insert('7. Discussion','Wait is minutes per passenger; paid, reserve and base overtime (OT) are officer-minutes per session. Δ is queue minus fixed. *Count of pairs with an absolute paid difference above 12 officer-minutes. Reserve and OT sum to the total difference before rounding. Delay varies for both policies. Demand stresses scale the manual share, representing a hypothetical surge. The two threshold/hold rows jointly change the opening threshold and minimum duration, so their individual effects cannot be separated. Intervals are pointwise. The tested settings do not establish a universal response-time or holiday-volume cutoff.')
insert('References','Field implementation. A proposed two-to-four-week observation pilot would record queue entries, officer requests, readiness, service starts and departures across ordinary and holiday sessions. Record standby location and breaks to assess deployment feasibility. When all three modeled counters are serving and the line continues to grow, flag the session for supervisory review. Officer redeployment or extra paid capacity would require a separate cost comparison. Shared service times omit variation by passenger class, staff handovers and equipment outages.')
insert('8. Policy brief','[7] HKSAR Government. General holidays for 2026 published. 16 May 2025. https://www.info.gov.hk/gia/general/202505/16/P2025051300353p.htm')
# Use sequential figure numbering after placing the queue profile before the staffing plot.
anchor('Figure 2. Simulated').text=anchor('Figure 2. Simulated').text.replace('Figure 2','Figure 1')
anchor('Figure 1. Waiting').text=anchor('Figure 1. Waiting').text.replace('Figure 1','Figure 2')
anchor('Reducing burst').text=anchor('Reducing burst').text.replace('Every paired interval','Every Table 4 paired interval')
anchor('Across 60 paired').add_run(' Exploratory runs identified a 15-passenger trigger with a 30-minute minimum opening as a candidate for independent evaluation.')
insert('7. Discussion','Two exploratory settings merit follow-up. With two-minute activation, the queue rule saved an estimated 0.60 minutes per passenger. At the reference three-minute delay, a 15-passenger trigger with a 30-minute hold saved 0.57 minutes and used 3.1 fewer officer-minutes per session. The latter may concentrate reserve time during sustained congestion. Both contrasts reuse evaluation days across several scenarios; confirmation requires fresh days before selecting either rule.')

from followup import followup, bounds
test=followup(run.totals)
heading('7. Discussion','Independent confirmation and decision criterion')
insert('7. Discussion','Before generating fresh days, we fixed 512 paired rosters (seeds 40000–40511) and nominated the 15-person/30-minute rule as primary. An earlier paired SD of 2.21 minutes implied a 95% half-width near 0.19 at this size. We required the wait-difference interval to lie below −0.50 minutes and the paid-time interval inside ±12 officer-minutes. Half a minute corresponds to roughly 208 passenger-minutes at the design load. This is a proposed management criterion. The six-person rule provides a secondary precision check. Neither rule was retuned.')
newrows=[rows[0]]
for j,name in [(1,'15 / 30 primary'),(2,'6 / 12 secondary')]:
    newrows.append(staffrow(name,test[:,[0,j],:]))
heading('7. Discussion','Table 6. Fresh-seed confirmation, same units and signs as Table 5.')
table('7. Discussion',newrows)
insert('7. Discussion','Both fresh comparisons met the 0.40-minute precision target. The primary estimate was a 0.46-minute saving, with plausible savings from 0.35 to 0.57 minutes. Its staffing interval met the equivalence criterion, while its waiting interval crossed the required half-minute saving. The candidate therefore fell short of the joint decision criterion. The fresh secondary interval also favors the queue rule under the modeled inputs.')
insert('Start empty','Load calibration. Only the product of the session and manual shares enters the passenger-count distribution. Daily totals cannot identify either share separately. The chosen product (0.0055) gives 417 expected manual arrivals. The assumed triangular service mean is 41 seconds, yielding about 285 officer-minutes of work against 240 base minutes and up to 48 reserve minutes. This near-capacity scenario makes deployment timing consequential. A 48% burst puts 61% of arrivals inside the 30-minute peak (48% plus one quarter of the remainder). Historical Hong Kong evidence [8] places manual clearance on a slower time scale than automated clearance; it does not calibrate these service parameters. Table 5 probes a lighter load, faster service, intermediate burst and larger base team.')
insert('6. Sensitivity','The initial 60-day staffing comparison averaged 5.572 versus 5.547 paid counter-hours (fixed versus queue). The paired difference was −1.51 officer-minutes [−3.56, +0.54]. Thirteen pairs exceeded the ±12-minute tolerance individually. Both policies used base overtime on 56 days; across all days it averaged 47.9 versus 47.0 officer-minutes. A tolerance on average staffing leaves appreciable day-to-day cover requirements.')
insert('References','Validation boundary. All 31 totals matched a fresh extract of the official departure CSV; resident and visitor counts also sum to each row total. No time-stamped manual-session observations or duty rosters were available. For field validation, observe matched two-hour windows across ordinary and busy dates. Record opening queue, arrivals, starts, completions, staffed positions and reserve requests, readiness and release. Fit shares, service durations and peak profiles on the first sessions of each day type; reserve later whole sessions for validation. Using their actual staffing, compare predicted and observed mean and 90th-percentile waits, queue trajectories and overtime. Report signed errors and coverage of predictive intervals by day type before evaluating a roster change.')
insert('8. Policy brief','[8] Security Bureau. Immigration control system. Legislative Council Panel on Security, May 2017, paper CB(2)1298/16-17(03), paragraph 9. https://www.legco.gov.hk/yr16-17/english/panels/se/papers/se20170505cb2-1298-3-e.pdf')
anchor('Across 60 paired').text='The initial 60-day comparison estimated a 0.35-minute saving for a six-person trigger. A separately specified comparison tested a 15-person trigger with a 30-minute minimum opening on 512 unused simulation days. It saved 0.46 minutes per passenger (95% interval 0.35–0.57) and 3.46 paid officer-minutes per session. The interval spans the proposed minimum worthwhile saving of 0.50 minutes. Retain the schedule as a benchmark and validate the manual-arrival and staffing assumptions in observed sessions.'
anchor('Retain a scheduled reserve request').text='Retain the minute-45 reserve request as the reference for the modeled two-hour session. In an independent comparison over 512 simulated sessions, waiting until 15 passengers were queued and holding the reserve open for at least 30 minutes saved an estimated 27 seconds per passenger. The 95% interval ran from 21 to 34 seconds saved. The reserve rule also used about 3.5 fewer paid officer-minutes per session on average. Staffing met the proposed tolerance, but the waiting interval included savings below the proposed 30-second threshold for changing practice. Treat that threshold as a management decision and confirm it with the supervisor. Before changing the roster, observe ordinary and busy sessions, recording manual queue entries, service starts and completions, and reserve response times. Use separate sessions to assess how accurately the model predicts waits and overtime. Until that check is complete, the evidence supports a conditional simulation result and provides a concrete candidate for a local evaluation.'
# Validate the bundled official extract and the date mapping on every reproduction.
from datetime import datetime
source=list(csv.DictReader(open('official_october_rows.csv')))
daily={r['date']:int(r['departures']) for r in csv.DictReader(open('departures.csv'))}
assert len(source)==len(daily)==31
for r in source:
    day=datetime.strptime(r['Date'],'%d-%m-%Y').date().isoformat()
    assert int(r['Total'])==daily[day]==sum(int(r[k]) for k in ('Hong Kong Residents','Mainland Visitors','Other Visitors'))
# Replace the original sensitivity table with a consistent resource comparison.
old=next(tb for tb in doc.tables if tb.cell(0,0).text=='One change at a time')
old._element.getparent().remove(old._element)
table('Reducing burst',[rows[0]]+[staffrow(name,v) for name,v in run.results.items()])
anchor('Table 4.').text='Table 4. Paired effects, queue minus fixed. Wait in minutes per passenger; paid time, reserve and overtime (OT) in officer-minutes. Last column counts sessions with an absolute paid-time difference over 12 minutes.'
anchor('Two exploratory settings').text=anchor('Two exploratory settings').text.replace('Both contrasts reuse evaluation days across several scenarios; confirmation requires fresh days before selecting either rule.','Both estimates use the exploratory days. The following experiment independently evaluates the 15-person rule.')
from docx.oxml import OxmlElement
for tb in doc.tables:
    tb.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
anchor('8. Policy brief').paragraph_format.page_break_before=True
doc.save('SEEM3410_Revised_Final.docx')
