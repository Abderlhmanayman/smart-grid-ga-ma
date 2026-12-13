import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from src.models import SCENARIOS, get_scenario
from gui_engine import run, validate, dispatch, enabled_appliances, execution_plan
from data.data import W_COST,W_PEAK,WINDOW_PENALTY,PEAK_PENALTY,PEAK_THRESHOLD_KW,GRID_CO2_KG_PER_KWH

st.set_page_config(page_title='GridLab | Smart Energy',page_icon='⚡',layout='wide')
st.markdown('''<style>.block-container{padding-top:2rem;max-width:1450px} [data-testid="stMetric"]{background:white;border:1px solid #DCE6EE;border-radius:14px;padding:16px} h1,h2,h3{letter-spacing:-.025em}</style>''',unsafe_allow_html=True)
st.caption('CAPITAL UNIVERSITY  /  AI310 · CS361  /  PROJECT 20')
st.title('⚡ GridLab | Smart energy optimizer')
st.write('Demand-side management · 24-hour scheduling · Genetic & Memetic algorithms')
with st.sidebar:
    st.header('Simulation controls')
    scenario=st.selectbox('Scenario',list(SCENARIOS),index=2,format_func=lambda x:x.replace('_',' ').title())
    mode=st.radio('Algorithm',['Compare GA & MA','GA only','MA only','Baseline only'])
    pop=st.slider('Population size',10,100,50)
    gen=st.slider('Generations',1,200,50)
    seed=st.number_input('Random seed',0,2147483600,42)
    cross=st.slider('Crossover probability',0.,1.,.8)
    mut=st.slider('Mutation probability',0.,1.,.1)
    tournament=st.slider('Tournament size',2,pop,3)
    elite=st.slider('Elitism',0,pop-1,2)
    init=st.selectbox('Initialization',['random','sobol'])
    seeded=st.checkbox('Include baseline in initial population',True)
    fraction=st.slider('MA local search fraction',.05,1.,.2)
    iterations=st.slider('MA local search iterations',1,20,10)
    repeats=st.slider('Independent runs per algorithm',1,30,1)
    st.caption('Same settings and paired seeds for both algorithms. Runtime is measured live.')
s=get_scenario(scenario)
st.info(s['description'])
inputs,results,method,archive=st.tabs(['01 · Configure','02 · Live results','03 · Model & methods','04 · Saved experiments'])
with inputs:
    st.subheader('Appliance profiles')
    st.caption('Hours are integers. Latest end is exclusive; 24 means midnight. Baseline start must fit the window.')
    st.caption('Enabled = included in all schedules and load calculations. Disabled devices stay in this table but use no power in the simulation. Fixed household load is always included.')
    state_key = 'appliance_profiles_v2_' + scenario
    revision_key = state_key + '_revision'
    hourly_key = 'hourly_v4_' + scenario
    hourly_revision = hourly_key + '_revision'
    def default_hourly():
        return pd.DataFrame({'hour': range(24), 'prices': s['prices'],
                             'solar_gen': s['solar_gen'], 'baseline': s['baseline']})
    if hourly_key not in st.session_state:
        st.session_state[hourly_key] = default_hourly()
        st.session_state[hourly_revision] = 0
    if state_key not in st.session_state:
        st.session_state[state_key] = pd.DataFrame(s['appliances']).assign(enabled=True)
        st.session_state[revision_key] = 0
    if st.session_state.get('last_appliance_scenario_v2') != scenario:
        if state_key+'_latest' in st.session_state:
            st.session_state[state_key] = st.session_state[state_key+'_latest'].copy()
            st.session_state[revision_key] += 1
        if hourly_key+'_latest' in st.session_state:
            st.session_state[hourly_key] = st.session_state[hourly_key+'_latest'].copy()
            st.session_state[hourly_revision] += 1
        st.session_state['last_appliance_scenario_v2'] = scenario
    editor_key = state_key + '_editor_' + str(st.session_state[revision_key])
    devices = st.data_editor(
        st.session_state[state_key], num_rows='fixed', key=editor_key,
        hide_index=True, use_container_width=True,
        column_order=['enabled','name','power_kw','duration_slots','interruptible','earliest_start','latest_end','default_start'],
        column_config={'enabled': st.column_config.CheckboxColumn('Enabled', help='Include this appliance in the simulation', default=True, required=True)})
    st.session_state[state_key+'_latest'] = devices.copy()
    count = int(devices['enabled'].fillna(False).sum())
    st.caption(f'{count} of {len(devices)} appliance profiles enabled · Changes apply when you run a new simulation.')

    def replace_devices(frame):
        st.session_state[state_key] = frame.reset_index(drop=True).copy()
        st.session_state[state_key+'_latest'] = st.session_state[state_key].copy()
        st.session_state[revision_key] += 1
        st.rerun()

    with st.container(border=True):
        st.markdown('**Appliance controls**')
        st.caption('Enable or disable devices without deleting their settings.')
        all_on, all_off, add, restore = st.columns(4)
        if all_on.button('Enable all', icon=':material/check_circle:',
                         key=state_key+'_all', disabled=count == len(devices),
                         use_container_width=True, help='Include every appliance in the simulation.'):
            replace_devices(devices.assign(enabled=True))
        if all_off.button('Disable all', icon=':material/remove_circle:',
                          key=state_key+'_none', disabled=count == 0,
                          use_container_width=True, help='Keep profiles but exclude all appliances.'):
            replace_devices(devices.assign(enabled=False))
        if add.button('Add appliance', icon=':material/add:', type='primary',
                      key=state_key+'_add', disabled=len(devices)>=20,
                      use_container_width=True, help='Add an editable appliance profile (maximum 20).'):
            existing = set(devices['name'])
            i = 1
            while f'New appliance {i}' in existing:
                i += 1
            new = dict(name=f'New appliance {i}', power_kw=1.0, duration_slots=1,
                       interruptible=False, earliest_start=0, latest_end=24,
                       default_start=0, enabled=True)
            replace_devices(pd.concat([devices, pd.DataFrame([new])], ignore_index=True))
        with restore.popover('Restore defaults', icon=':material/restart_alt:',
                             use_container_width=True):
            st.markdown('**Restore this scenario?**')
            st.caption('Reset appliance profiles, enabled flags, tariffs, solar and fixed load. Other scenarios and algorithm settings are unchanged.')
            if st.button('Confirm restore', icon=':material/restart_alt:',
                         key=editor_key+'_restore', use_container_width=True):
                st.session_state[hourly_key] = default_hourly()
                st.session_state[hourly_key+'_latest'] = st.session_state[hourly_key].copy()
                st.session_state[hourly_revision] += 1
                if st.session_state.get('simulation_v2') and st.session_state['simulation_v2'][4] == scenario:
                    st.session_state.pop('simulation_v2')
                st.session_state[state_key+'_notice'] = 'Scenario defaults restored. Run a new simulation to refresh results.'
                replace_devices(pd.DataFrame(s['appliances']).assign(enabled=True))

        with st.expander('Remove appliances', expanded=False, icon=':material/delete_outline:'):
            st.caption('Use Disable all or the Enabled column for temporary exclusions. Delete only to remove a profile from this scenario table.')
            remove = st.multiselect('Appliances to remove', list(range(len(devices))),
                format_func=lambda i: f'{i+1}. {devices.iloc[i]["name"]}', key=editor_key+'_remove',
                placeholder='Select appliances to delete', disabled=devices.empty)
            if remove:
                st.warning(f'{len(remove)} appliance profile(s) will be removed from this scenario table.')
                confirmation_key = editor_key+'_confirm_delete_'+'_'.join(map(str,sorted(remove)))
                confirmed = st.checkbox('I confirm removal of the selected profiles', key=confirmation_key)
            else:
                confirmed = False
            if st.button('Delete selected', icon=':material/delete:',
                         key=editor_key+'_delete', disabled=not (remove and confirmed),
                         use_container_width=True):
                st.session_state[state_key+'_notice'] = f'{len(remove)} appliance profile(s) removed.'
                replace_devices(devices.drop(index=remove))
    notice = st.session_state.pop(state_key+'_notice', None)
    if notice:
        st.success(notice)
    if not count:
        st.info('No appliances enabled. Running the simulation will evaluate fixed household load and solar only.')
    st.subheader('Hourly environment')
    st.caption('Prices are illustrative price units/kWh, not an official currency tariff. Solar and fixed load are kW.')
    hourly = st.data_editor(st.session_state[hourly_key], disabled=['hour'],
                            key=hourly_key+'_editor_'+str(st.session_state[hourly_revision]),
                            hide_index=True, use_container_width=True)
    st.session_state[hourly_key+'_latest'] = hourly.copy()
    launch=st.button('Run simulation',type='primary',use_container_width=True)
params=dict(population_size=pop,generations=gen,crossover_probability=cross,mutation_probability=mut,tournament_size=tournament,elitism=elite,init_method=init,seed_baseline=seeded,local_search_fraction=fraction,local_search_iterations=iterations)
if launch:
    st.session_state.pop('simulation_v2',None)
    try:
        s['appliances']=enabled_appliances(devices.to_dict('records'))
        for k in ('prices','solar_gen','baseline'): s[k]=hourly[k].tolist()
        validate(s)
        algs={'Compare GA & MA':['GA','MA'],'GA only':['GA'],'MA only':['MA'],'Baseline only':[]}[mode]
        algs, effective_params, plan_note = execution_plan(s, params, algs)
        records=[]; first=None
        with st.spinner('Optimizing schedules…'):
            progress=st.progress(0.)
            for i in range(repeats if algs else 1):
                output=run(s,effective_params,int(seed)+i,algs)
                if first is None: first=output
                for name,r in output.items():
                    records.append(dict(algorithm=name,seed=int(seed)+i,seconds=r['seconds'],**{k:r['metrics'][k] for k in ('fitness','cost','peak_grid','co2','violations')}))
                progress.progress((i+1)/(repeats if algs else 1))
        st.session_state['simulation_v2']=(s,first,records,effective_params,scenario,int(seed),plan_note)
        st.success('Simulation complete. Open Live results.')
    except (ValueError,TypeError,KeyError,OverflowError) as e: st.error(str(e))
with results:
    if 'simulation_v2' not in st.session_state: st.info('Configure your inputs and run a simulation first.')
    else:
        sc,out,records,p,scenario_used,seed_used,plan_note=st.session_state['simulation_v2']
        st.caption('Results reflect the last completed simulation, not unsaved edits in Configure.')
        st.caption(f'Completed snapshot: {scenario_used} · seed {seed_used} · {p["generations"]} generations. Charts show the first run; statistics include all runs.')
        st.caption(f'Enabled appliances at last run: {len(sc["appliances"])} · ' + (', '.join(a['name'] for a in sc['appliances']) or 'None'))
        if plan_note: st.info(plan_note)
        base=out['Baseline']['metrics']; winner=min(out,key=lambda n:out[n]['metrics']['fitness']); m=out[winner]['metrics']
        def saving(k,v): return None if base[k]==0 else 100*(base[k]-v)/base[k]
        st.subheader(f'Lowest fitness: {winner}' if len(out)>1 else 'Baseline results (no optimization run)')
        for c,k,label,unit in zip(st.columns(4),['cost','peak_grid','co2','fitness'],['Daily cost','Grid peak','CO₂','Fitness'],[' units',' kW',' kg','']):
            v=saving(k,m[k]); c.metric(label,f'{m[k]:.3f}{unit}',None if v is None else f'{v:+.1f}% reduction',delta_color='normal')
        rows=[]
        for n,r in out.items():
            a=r['metrics']; rows.append({'Algorithm':n,'Cost':a['cost'],'Grid peak kW':a['peak_grid'],'CO₂ kg':a['co2'],'Grid kWh':a['grid_kwh'],'Fitness':a['fitness'],'Violations':a['violations'],'Runtime s':r['seconds'],'Cost saving %':saving('cost',a['cost']),'Peak shaving %':saving('peak_grid',a['peak_grid']),'CO₂ saving %':saving('co2',a['co2']),'Evaluations':r['history']['total_evaluations'] if r['history'] else 0})
        df=pd.DataFrame(rows); st.dataframe(df,hide_index=True,use_container_width=True)
        st.download_button('Download comparison CSV',df.to_csv(index=False),'comparison.csv','text/csv')
        for key,label in [('load_kw','Total household demand (kW)'),('grid_kw','Grid import (kW)')]:
            fig=go.Figure()
            for n,r in out.items(): fig.add_scatter(x=list(range(24)),y=r['metrics'][key],name=n,line_shape='hv')
            fig.add_scatter(x=list(range(24)),y=sc['solar_gen'],name='Solar available',line=dict(dash='dot'))
            fig.add_scatter(x=list(range(24)),y=sc['prices'],name='Tariff',yaxis='y2',line=dict(dash='dash'))
            fig.update_layout(title=label,xaxis=dict(title='Hour',dtick=2),yaxis=dict(title='kW'),yaxis2=dict(title='Price units/kWh',overlaying='y',side='right'),legend=dict(orientation='h',y=-.25))
            st.plotly_chart(fig,use_container_width=True,key=key)
        cols=st.columns(2)
        for c,k in zip(cols,['Cost','CO₂ kg']): c.plotly_chart(px.bar(df,x='Algorithm',y=k,color='Algorithm',title=k),use_container_width=True)
        if len(out)>1: st.subheader('Evolution and convergence')
        combined=go.Figure()
        for n,r in out.items():
            h=r['history']
            if h is None: continue
            fig=go.Figure()
            for k in ('best_fitness','average_fitness'): fig.add_scatter(y=h[k],name=k.replace('_',' ').title())
            fig.update_layout(title=n+' evolution',xaxis_title='Generation (0 = initial)',yaxis_title='Fitness (lower is better)')
            st.plotly_chart(fig,use_container_width=True,key='evo'+n)
            combined.add_scatter(y=h['best_fitness'],name=n)
        if len(out)>1:
            combined.update_layout(title='Best fitness comparison',xaxis_title='Generation',yaxis_title='Fitness'); st.plotly_chart(combined,use_container_width=True)
        st.subheader('Actual appliance operation')
        chosen=st.selectbox('Schedule to inspect',list(out))
        masks=dispatch(out[chosen]['schedule'],sc)
        names=[a['name'] for a in sc['appliances']]
        if names:
            st.plotly_chart(go.Figure(go.Heatmap(z=masks,x=list(range(24)),y=names,zmin=0,zmax=1,colorscale=[[0,'#E4EDF4'],[1,'#087F75']],showscale=False)).update_layout(xaxis_title='Hour · green = running',height=max(350,35*len(names))),use_container_width=True)
        else:
            st.info('No appliance operating schedule: all appliance profiles were disabled or removed.')
        schedule_df=pd.DataFrame({'Appliance':names,'Start':out[chosen]['schedule'],'Operating hours':[', '.join(f'{i:02}:00' for i,on in enumerate(mask) if on) for mask in masks]})
        if names:
            st.dataframe(schedule_df,hide_index=True); st.download_button('Download schedule',schedule_df.to_csv(index=False),'schedule.csv')
        st.subheader('Repeated-run statistics')
        raw=pd.DataFrame(records); stats=raw.groupby('algorithm')[['fitness','cost','peak_grid','co2','seconds']].agg(['mean','std','min']); stats.columns=[' '.join(c) for c in stats.columns]; st.dataframe(stats)
        st.caption('Sample standard deviation is undefined for a single run.')
        st.download_button('Download all runs',raw.to_csv(index=False),'runs.csv')
with method:
    st.subheader('Encoding & objective')
    st.write('Each gene is the first operating hour of one appliance. Interruptible cycles use the existing price/load heuristic to allocate remaining hours. Non-interruptible cycles run continuously.')
    st.code(f'Fitness = {W_COST} × cost / baseline cost + {W_PEAK} × grid peak / baseline grid peak + {WINDOW_PENALTY} × violations + {PEAK_PENALTY} × max(0, grid peak − {PEAK_THRESHOLD_KW}) / {PEAK_THRESHOLD_KW}')
    st.write(f'Grid import = max(0, demand − solar). CO₂ = grid kWh × {GRID_CO2_KG_PER_KWH} kg/kWh (existing project assumption). No export credit.')
    st.markdown('**GA:** Initialize → evaluate → tournament selection → one-point crossover → random-reset mutation → elitist replacement → repeat.\n\n**MA:** Same evolutionary operators plus local search shifting start hours by ±1 or ±2; accepted improvements update the chromosome.')
    st.caption('Selection, crossover and mutation operator types are fixed by the original implementation; their strengths/probabilities and elitism are configurable.')
with archive:
    from pathlib import Path
    st.caption('Original team experiment files; not recalculated by the current simulation.')
    for path in sorted((Path(__file__).parent/'results').glob('*.csv')):
        with st.expander(path.name):
            st.dataframe(pd.read_csv(path),use_container_width=True)
            st.download_button('Download '+path.name,path.read_bytes(),path.name,key=str(path))
