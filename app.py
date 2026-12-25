from datetime import date, timedelta
import io
import pandas as pd
import streamlit as st
from db import connect, init_db, insert_candidates, list_candidates, change_stage, update_followup, mark_contact, STAGES
from logic import FIELDS, import_csv, overdue, metrics, summary, parse_date

st.set_page_config(page_title='RecruitFlow AI',page_icon='📋',layout='wide')

# PHASE4_UI
st.markdown("""<style>
.block-container {max-width: 1250px; padding-top: 2rem; padding-bottom: 3rem;}
[data-testid="stMetric"] {border:1px solid #dce5f1; border-radius:12px; padding:14px; background:rgba(90,140,205,.06);}
[data-testid="stMetricValue"] {font-weight:700;}
h1,h2,h3 {letter-spacing:-.025em;}
[data-testid="stTabs"] button {font-weight:600;}
</style>""",unsafe_allow_html=True)
st.title('RecruitFlow AI')
st.caption('Recruitment operations workflow | Portfolio build')
st.info('Local-first application. Use fictional data for demonstrations. This version has no user authentication or candidate messaging.')
conn = connect()
init_db(conn)

with st.sidebar:
    st.header('Operations settings')
    threshold = st.number_input('Overdue grace period (days)',min_value=0,max_value=30,value=0)
    st.caption('A follow-up becomes overdue after its due date plus the grace period.')
    st.divider()
    st.write('**Demo controls**')
    if st.button('Load fictional sample candidates'):
        today = date.today()
        samples=[]
        for i in range(24):
            samples.append(dict(name=f'Sample Candidate {i+1:02d}',email=f'candidate{i+1}@example.test',
                role='Operations Associate' if i%2 else 'Data Analyst',stage=STAGES[i%6],
                applied_date=(today-timedelta(days=20-i%12)).isoformat(),
                last_contact=(today-timedelta(days=8-i%5)).isoformat(),
                next_followup=(today+timedelta(days=i%7-4)).isoformat(),
                owner='Recruiter A' if i%3 else 'Recruiter B'))
        added=insert_candidates(conn,samples)
        st.success(f'Inserted {added} fictional records. Existing duplicates skipped.')
    st.caption('SQLite file: recruitflow.db (created locally).')

records=list_candidates(conn)
m=metrics(records,threshold_days=threshold)
a,b,c,d,e=st.columns(5)
for col,label,key in [(a,'Applications','total'),(b,'Active','active'),(c,'Overdue','overdue'),(d,'Unassigned','unassigned'),(e,'Joined','joined')]:
    col.metric(label,m[key])

intake,pipeline,actions,report,intelligence_page=st.tabs(['📥 Intake','📊 Pipeline','🚨 Follow-ups','📝 Management report','🧠 Operational Intelligence'])
with intake:
    st.subheader('Import candidate records')
    template=pd.DataFrame([dict(name='Example Candidate',email='example@example.test',role='Operations Associate',
        stage='Applied',applied_date=date.today().isoformat(),last_contact='',next_followup='',owner='Recruiter A')])
    st.download_button('Download CSV template',template.to_csv(index=False).encode(),'recruitflow_template.csv','text/csv')
    upload=st.file_uploader('Upload a CSV with the template headers',type='csv')
    if upload is not None:
        if upload.size > 2_000_000:
            st.error('CSV exceeds 2 MB limit')
        else:
            try:
                valid,issues,corrections=import_csv(upload.getvalue().decode('utf-8-sig'))
                st.write(f'{len(valid)} valid rows; {len(issues)} invalid or duplicate rows; {len(corrections)} normalized rows')
                if corrections: st.dataframe(pd.DataFrame(corrections),hide_index=True)
                if issues:
                    st.dataframe(pd.DataFrame(issues),hide_index=True)
                    st.download_button('Download exception report',pd.DataFrame(issues).to_csv(index=False),'import_exceptions.csv','text/csv')
                if st.button('Import valid rows',type='primary'):
                    added=insert_candidates(conn,valid)
                    st.success(f'Imported {added} records; {len(valid)-added} existing records skipped.')
                    st.rerun()
            except (UnicodeError,ValueError) as exc:
                st.error(str(exc))
with pipeline:
    st.subheader('Candidate pipeline')
    if records:
        counts=pd.Series({s:sum(r['stage']==s for r in records) for s in STAGES})
        st.bar_chart(counts)
        view=pd.DataFrame(records)[['id','name','email','role','stage','owner','next_followup','applied_date']]
        st.dataframe(view,hide_index=True,width='stretch')
        st.markdown('#### Update stage')
        chosen=st.selectbox('Candidate',records,format_func=lambda r:f"#{r['id']} · {r['name']} · {r['stage']}")
        new_stage=st.selectbox('New stage',STAGES,index=STAGES.index(chosen['stage']))
        note=st.text_input('Reason / handoff note (optional)',max_chars=250)
        if st.button('Save stage change'):
            if change_stage(conn,chosen['id'],new_stage,note):
                st.success('Saved to SQLite and recorded in audit history.')
                st.rerun()
            else: st.info('No change required.')
        history=pd.read_sql_query('SELECT * FROM activity ORDER BY id DESC LIMIT 100',conn)
        st.markdown('#### Recent stage-change audit history')
        st.dataframe(history,hide_index=True,width='stretch')
    else: st.info('Load sample records or import a CSV to begin.')
with actions:
    st.subheader('Overdue follow-up queue')
    late=overdue(records,threshold_days=threshold)
    if late:
        st.dataframe(pd.DataFrame(late)[['id','name','role','stage','owner','next_followup']],hide_index=True,width='stretch')
        st.download_button('Export overdue queue',pd.DataFrame(late).to_csv(index=False),'overdue_followups.csv','text/csv')
    else: st.success('No overdue follow-ups detected.')
    st.caption('Alerts are based on due dates, not automated emails. Recruiters review and act on each case.')
    st.subheader('Recruiter assignment and follow-up management')
    if records:
        chosen=st.selectbox('Candidate to manage',records,format_func=lambda r:f"#{r['id']} · {r['name']}",key='manage')
        with st.form('assign'):
            owner=st.text_input('Recruiter',value=chosen['owner'] or '')
            due=st.text_input('Next follow-up date (YYYY-MM-DD)',value=chosen['next_followup'] or '')
            note=st.text_input('Reason / note')
            if st.form_submit_button('Save assignment and deadline'):
                try:
                    update_followup(conn,chosen['id'],owner.strip(),parse_date(due),note)
                    st.rerun()
                except ValueError as exc: st.error(str(exc))
        with st.form('contact'):
            contacted=st.date_input('Contact completed on',value=date.today())
            contact_note=st.text_input('Contact note')
            if st.form_submit_button('Record contact'):
                mark_contact(conn,chosen['id'],contacted.isoformat(),contact_note)
                st.rerun()
        st.subheader('Operational audit log')
        st.dataframe(pd.read_sql_query('SELECT * FROM operations_log ORDER BY id DESC LIMIT 100',conn),hide_index=True)

with report:
    st.subheader('Daily operational summary')
    text=summary(records,threshold_days=threshold)
    st.write(text)
    st.download_button('Download management summary',text,'daily_operations_report.txt','text/plain')
    st.caption('Rules-based summary calculated from saved records. No LLM/API is used in this version.')

with intelligence_page:
    # PHASE3_MARKER
    from db import init_phase3, edit_candidate
    from logic import stage_age_rows, workload_rows
    init_phase3(conn)

    st.header('Operational Intelligence')
    edit_tab, intelligence_tab, workload_tab = st.tabs(['✏️ Candidate editor','⏱️ Bottlenecks & waiting time','👥 Recruiter workload'])
    with edit_tab:
        st.caption('Correct candidate records without reimporting. All changes are audited.')
        if records:
            target=st.selectbox('Candidate to correct',records,format_func=lambda r:f"#{r['id']} · {r['name']} · {r['email']}",key='phase3_target')
            with st.form('candidate_correction'):
                name=st.text_input('Candidate name',value=target['name'])
                email=st.text_input('Email',value=target['email'])
                role=st.text_input('Applied role',value=target['role'])
                applied=st.text_input('Application date (YYYY-MM-DD)',value=target['applied_date'])
                reason=st.text_input('Reason for correction (required)')
                if st.form_submit_button('Save corrected record'):
                    try:
                        count=edit_candidate(conn,target['id'],{'name':name,'email':email,'role':role,'applied_date':applied},reason)
                        if count: st.success(f'{count} fields corrected and audited.')
                        else: st.info('No changes detected.')
                        st.rerun()
                    except ValueError as exc: st.error(str(exc))
            st.subheader('Record correction history')
            st.dataframe(pd.read_sql_query('SELECT candidate_id,field,old_value,new_value,reason,changed_at FROM record_corrections ORDER BY id DESC LIMIT 200',conn),hide_index=True,width='stretch')
    with intelligence_tab:
        st.caption('Historical imported records may have estimated waiting times. Only stage changes captured by the audit are measured.')
        stage_limit=st.number_input('Flag current-stage age above (days)',min_value=1,max_value=180,value=5)
        activity=[dict(r) for r in conn.execute('SELECT candidate_id,new_stage,changed_at FROM activity')]
        ages=stage_age_rows(records,activity)
        if ages:
            df=pd.DataFrame(ages)
            st.metric('Candidates above age threshold',int((df['days_in_current_stage']>stage_limit).sum()))
            st.bar_chart(df.groupby('stage')['days_in_current_stage'].mean().reindex(list(STAGES[:5])).fillna(0))
            st.dataframe(df.sort_values('days_in_current_stage',ascending=False),hide_index=True,width='stretch')
            st.download_button('Export waiting-time analysis',df.to_csv(index=False),'stage_waiting_times.csv','text/csv')
        else: st.info('No active candidates to analyze.')
    with workload_tab:
        work=workload_rows(records,threshold_days=threshold)
        if work:
            df=pd.DataFrame(work)
            st.bar_chart(df.set_index('recruiter')[['active','overdue']])
            st.dataframe(df,hide_index=True,width='stretch')
            st.download_button('Export workload report',df.to_csv(index=False),'recruiter_workload.csv','text/csv')
        else: st.info('No active candidates.')


conn.close()
