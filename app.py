import pandas as pd
import numpy as nppython -m venv venv

import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import dash
from dash import dcc, html, Input, Output, dash_table
# Am importat toate componentele necesare din modulul Format
from dash.dash_table.Format import Format, Scheme, Group, Symbol, Sign 
from dash.dash_table import DataTable
from datetime import datetime, timedelta
from sklearn.linear_model import LinearRegression
import random
import os

# Setăm seed pentru reproducibilitate
np.random.seed(42)
random.seed(42)

# ============================================================================ 
# PASUL 0: GENEREAZĂ DATELE INTERN (LOGICA generate_data.py mutată aici)
# ============================================================================ 

# Configurări
NUM_INCHIRIERI = 500
FACTOR_CRESTERE_ESTIMAT = 1.50

# Date pentru generare
TIPURI_MASINI = ['Sedan', 'SUV', 'Hatchback', 'Coupe', 'Cabrio']
SUBTIPURI = {
    'Sedan': ['Compact', 'Standard', 'Premium'],
    'SUV': ['Compact', 'Standard', 'Full-Size'],
    'Hatchback': ['Compact', 'Standard'],
    'Coupe': ['Sport', 'Luxury'],
    'Cabrio': ['Sport', 'Luxury']
}
CLASE = ['Economica', 'Medie', 'Premium', 'Lux']
EDUCATIE = ['Liceu', 'Facultate', 'Master', 'Doctorat']
STARE_CIVILA = ['Necasatorit', 'Casatorit', 'Divortat', 'Vaduv']

# Mapping pentru prețuri realiste
PRETURI_CLASE = {
    'Economica': (300, 540),
    'Medie': (540, 900),
    'Premium': (900, 1500),
    'Lux': (1500, 2700)
}

# Perioada pentru date: ultimii 18 luni
DATA_SFARSIT_PERIOADA = datetime(2025, 10, 31)
DATA_INCEPUT_PERIOADA = DATA_SFARSIT_PERIOADA - timedelta(days=540)

def genereaza_data_random_cu_trend(start_date, end_date):
    """Generează o dată aleatoare cu o probabilitate mai mare pentru datele mai recente (trend)."""
    delta = end_date - start_date
    days_array = np.arange(delta.days + 1)
    weights = days_array 
    probabilities = weights / np.sum(weights)
    random_days = np.random.choice(days_array, p=probabilities)
    return start_date + timedelta(days=int(random_days))

def genereaza_durata_random():
    """Generează o durată de închiriere realistă (1-21 zile)."""
    durate = [1, 2, 3, 5, 7, 10, 14, 21]
    probabilitati = [0.1, 0.1, 0.1, 0.1, 0.2, 0.2, 0.1, 0.1]
    return np.random.choice(durate, p=probabilitati)

def genereaza_baza_date_intern():
    """Generează baza de date completă."""
    
    date_generare = []
    
    for i in range(1, NUM_INCHIRIERI + 1):
        tip_masina = random.choice(TIPURI_MASINI)
        subtip_masina = random.choice(SUBTIPURI[tip_masina])
        
        if subtip_masina in ['Premium', 'Luxury']:
            clasa_masina = np.random.choice(['Premium', 'Lux'], p=[0.4, 0.6])
        elif subtip_masina in ['Standard']:
            clasa_masina = np.random.choice(['Medie', 'Premium'], p=[0.6, 0.4])
        else: # Compact
            clasa_masina = np.random.choice(['Economica', 'Medie'], p=[0.5, 0.5])
        
        # Preț pe zi (Actual)
        pret_min, pret_max = PRETURI_CLASE[clasa_masina]
        pret_pe_zi = round(random.uniform(pret_min, pret_max), 2)
        
        # Preț estimat pe zi (pentru proiecție viitoare)
        pret_estimat_pe_zi = round(pret_pe_zi * FACTOR_CRESTERE_ESTIMAT, 2)
        
        # Date închiriere (Folosim funcția cu trend)
        data_inceput = genereaza_data_random_cu_trend(DATA_INCEPUT_PERIOADA, DATA_SFARSIT_PERIOADA)
        durata = genereaza_durata_random()
        data_sfarsit_inchiriere = data_inceput + timedelta(days=int(durata))
        
        # Profil client
        if clasa_masina == 'Economica':
            varsta_client = int(np.random.normal(28, 5))
            venit_client = int(np.random.normal(2500, 500))
            educatie_client = np.random.choice(EDUCATIE[:2], p=[0.6, 0.4])
        elif clasa_masina == 'Medie':
            varsta_client = int(np.random.normal(35, 7))
            venit_client = int(np.random.normal(4000, 800))
            educatie_client = np.random.choice(EDUCATIE[1:3], p=[0.5, 0.5])
        elif clasa_masina == 'Premium':
            varsta_client = int(np.random.normal(42, 8))
            venit_client = int(np.random.normal(7000, 1200))
            educatie_client = np.random.choice(EDUCATIE[2:], p=[0.4, 0.6])
        else:  # Lux
            varsta_client = int(np.random.normal(48, 10))
            venit_client = int(np.random.normal(12000, 2500))
            educatie_client = np.random.choice(EDUCATIE[2:], p=[0.3, 0.7])
        
        varsta_client = max(21, min(75, varsta_client))
        venit_client = max(1500, venit_client)
        stare_civila = random.choice(STARE_CIVILA)
        
        date_generare.append({
            'id_inchiriere': f'INK{i:04d}',
            'tip_masina': tip_masina,
            'subtip_masina': subtip_masina,
            'clasa_masina': clasa_masina,
            'pret_pe_zi': pret_pe_zi,
            'pret_estimat_pe_zi': pret_estimat_pe_zi,
            'data_inceput': data_inceput,
            'data_sfarsit': data_sfarsit_inchiriere,
            'varsta_client': varsta_client,
            'venit_client': venit_client,
            'educatie_client': educatie_client,
            'stare_civila': stare_civila
        })
    
    return pd.DataFrame(date_generare)

# ============================================================================ 
# PASUL 1: ÎNCĂRCAREA ȘI PREGĂTIREA DATELOR (Aici se folosește funcția internă)
# ============================================================================ 

def load_and_prepare_data(df):
    df['durata_zile'] = (df['data_sfarsit'] - df['data_inceput']).dt.days
    
    # CALCUL NOU 1: Coloană pentru Venitul Total Actual
    df['venit_total_actual'] = df['pret_pe_zi'] * df['durata_zile']
    
    # CALCUL NOU 2: Coloană pentru Venitul Total Estimat
    df['venit_total_estimat'] = df['pret_estimat_pe_zi'] * df['durata_zile']
    
    df['venit_total'] = df['venit_total_actual']
    
    return df

# Generează datele imediat la pornirea scriptului
df_raw = genereaza_baza_date_intern()
df = load_and_prepare_data(df_raw.copy())
CLASE_MASINI = ['Fără Focus'] + df['clasa_masina'].unique().tolist() if not df.empty else ['Fără Focus']




# ============================================================================ 
# CERINȚA 1: Ponderea FIECĂRUI TIP/SUBTIP DE MAȘINĂ
# ============================================================================ 
def analiza_pondere_tipuri(df):
    pondere_tip = df['tip_masina'].value_counts()
    pondere_tip_procent = (pondere_tip / len(df) * 100).round(2)
    pondere_subtip = df['subtip_masina'].value_counts()
    pondere_subtip_procent = (pondere_subtip / len(df) * 100).round(2)
    
    fig_tip = px.pie(
        values=pondere_tip_procent.values,  
        names=pondere_tip_procent.index,
        title='Ponderea Tipurilor de Mașini în Total Închirieri',
        hole=0.3,
        color_discrete_sequence=px.colors.sequential.Teal
    )
    
    fig_subtip = px.bar(
        x=pondere_subtip_procent.index,
        y=pondere_subtip_procent.values,
        title='Ponderea Subtipurilor de Mașini (%)',
        labels={'x': 'Subtip Mașină', 'y': 'Procent (%)'},
        text=pondere_subtip_procent.values,
        color=pondere_subtip_procent.values,
        color_continuous_scale=px.colors.sequential.Agsunset
    )
    fig_subtip.update_traces(texttemplate='%{text:.2f}%', textposition='outside')
    fig_subtip.update_layout(coloraxis_showscale=False)
    
    return fig_tip, fig_subtip

# ============================================================================ 
# CERINȚA 2: CEA MAI PROFITABILĂ/NEPROFITABILĂ CLASĂ
# ============================================================================ 

def analiza_profitabilitate_clase(df, data_inceput, data_sfarsit):
    # Conversie la formatul intern de DataTime (în cazul în care vin din DatePicker)
    start_date = pd.to_datetime(data_inceput).normalize()
    end_date = pd.to_datetime(data_sfarsit).normalize()
    
    mask = (df['data_inceput'] >= start_date) & (df['data_inceput'] <= end_date)
    df_perioada = df[mask]
    
    profitabilitate = df_perioada.groupby('clasa_masina').agg({
        'venit_total': 'sum',
        'id_inchiriere': 'count'
    }).rename(columns={'id_inchiriere': 'numar_inchirieri'})
    
    profitabilitate['venit_mediu'] = (profitabilitate['venit_total'] / profitabilitate['numar_inchirieri']).round(2)
    profitabilitate['venit_total'] = profitabilitate['venit_total'].round(2)
    profitabilitate = profitabilitate.sort_values('venit_total', ascending=False)
    
    fig = make_subplots(
        rows=1, cols=2,
        subplot_titles=('Venit Total pe Clasă', 'Venit Mediu per Închiriere'),
        specs=[[{'type': 'bar'}, {'type': 'bar'}]]
    )
    
    fig.add_trace(go.Bar(x=profitabilitate.index, y=profitabilitate['venit_total'], name='Venit Total', marker_color='#1abc9c'), row=1, col=1)
    fig.add_trace(go.Bar(x=profitabilitate.index, y=profitabilitate['venit_mediu'], name='Venit Mediu', marker_color='#f1c40f'), row=1, col=2)
    
    fig.update_layout(title_text='Profitabilitatea Claselor de Mașini', showlegend=False)
    
    return fig, profitabilitate

# ============================================================================ 
# CERINȚA 3: RELAȚIA PROFIL CLIENT - TIP MAȘINĂ
# ============================================================================ 

def analiza_profil_client_masina(df):
    fig_varsta = px.box(df, x='tip_masina', y='varsta_client', title='Distribuția Vârstei Clienților pe Tip Mașină', color='tip_masina', color_discrete_sequence=px.colors.qualitative.Dark24)
    fig_venit = px.violin(df, x='tip_masina', y='venit_client', title='Distribuția Venitului Clienților pe Tip Mașină', color='tip_masina', box=True, color_discrete_sequence=px.colors.qualitative.G10)
    crosstab = pd.crosstab(df['educatie_client'], df['tip_masina'], normalize='index') * 100
    fig_educatie = px.imshow(crosstab, title='Relația Educație - Tip Mașină (%)', labels=dict(x="Tip Mașină", y="Nivel Educație", color="Procent"), text_auto='.1f', aspect="auto", color_continuous_scale='tempo')
    crosstab_civil = pd.crosstab(df['stare_civila'], df['clasa_masina'], normalize='index') * 100
    fig_civil = px.bar(crosstab_civil, title='Preferințe Clasă Mașină pe Stare Civilă', barmode='group', color_discrete_sequence=px.colors.qualitative.Set1)
    return fig_varsta, fig_venit, fig_educatie, fig_civil

# ============================================================================ 
# CERINȚA 4: ESTIMAREA VENITURILOR VIITOARE (Bazat pe Regresia Liniară)
# ============================================================================ 

def estimare_venituri_viitoare(df, luni_predictie=6):
    df_copy = df.copy()
    
    # 1. Pregătirea datelor istorice
    df_copy['luna_an'] = df_copy['data_inceput'].dt.to_period('M')
    venituri_lunare = df_copy.groupby('luna_an')['venit_total_actual'].sum().reset_index()
    
    venituri_lunare['luna_dt'] = venituri_lunare['luna_an'].dt.to_timestamp()
    venituri_lunare['luna_str'] = venituri_lunare['luna_dt'].dt.strftime('%b %Y')
    
    X_istoric = np.arange(len(venituri_lunare)).reshape(-1, 1)
    y_istoric = venituri_lunare['venit_total_actual'].values
    
    if len(y_istoric) == 0:
        fig = go.Figure()
        fig.update_layout(title='Estimarea Veniturilor Viitoare (Fără Date Istorice)')
        return fig, np.array([]), []

    # 2. Regresia Liniară (Antrenament)
    model = LinearRegression()
    model.fit(X_istoric, y_istoric)
    
    # 3. Calcularea lunilor viitoare pentru predicție
    ultima_data = venituri_lunare['luna_dt'].iloc[-1]
    
    luni_viitoare_dt = []
    for i in range(1, luni_predictie + 1):
        luna_viitoare = ultima_data + pd.DateOffset(months=i)
        luni_viitoare_dt.append(luna_viitoare)
        
    X_predictie = np.arange(len(venituri_lunare), len(venituri_lunare) + luni_predictie).reshape(-1, 1)
    
    # 4. Predicția
    predictii = model.predict(X_predictie)
    predictii[predictii < 0] = 0
    
    luni_viitoare_str_plot = [dt.strftime('%b %Y') for dt in luni_viitoare_dt]
    luni_viitoare_str_list = [dt.strftime('%Y-%m') for dt in luni_viitoare_dt]
    
    # 5. Construirea Graficului
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=venituri_lunare['luna_str'], 
        y=venituri_lunare['venit_total_actual'], 
        mode='lines+markers', 
        name='Date Istorice (Actual)', 
        line=dict(color='#2980b9')
    ))
    
    fig.add_trace(go.Scatter(
        x=venituri_lunare['luna_str'], 
        y=model.predict(X_istoric), 
        mode='lines', 
        name='Trend Istoric (Regresie)', 
        line=dict(color='#27ae60', dash='dash')
    ))

    fig.add_trace(go.Scatter(
        x=luni_viitoare_str_plot, 
        y=predictii, 
        mode='lines+markers', 
        name='Predicții (Trend Piață)', 
        line=dict(color='#e74c3c', dash='dot')
    ))
    
    toate_lunile_plot = venituri_lunare['luna_str'].tolist() + luni_viitoare_str_plot
    
    fig.update_layout(
        title='Estimarea Veniturilor Viitoare (Proiecție Regresie Liniară)', 
        xaxis_title='Lună', 
        yaxis_title='Venit Total', 
        hovermode='x unified',
        xaxis=dict(
            type='category', 
            categoryorder='array', 
            categoryarray=toate_lunile_plot,
            nticks=len(toate_lunile_plot),
            automargin=True
        )
    )
    
    return fig, predictii, luni_viitoare_str_list

# ============================================================================ 
# CERINȚA 5: SIMULARE IMPACT MODIFICARE ATRUBUTE (Preț, Cantitate, Prezentare)
# ============================================================================ 

def simulare_impact_complex(df, modificare_pret_procent, modificare_durata_procent, clasa_focus):
    
    # 1. Factori de Modificare
    modificare_pret_factor = 1 + (modificare_pret_procent / 100.0)
    modificare_durata_factor = 1 + (modificare_durata_procent / 100.0)
    
    # Factor pentru Modalitatea de Prezentare (Focusul pe o clasă anume)
    # Simulează un efort de marketing/prezentare care afectează volumul (cantitatea/durata)
    FACTOR_FOCUS_PREZENTARE = 1.05 # +5% efect asupra duratei/cantității pentru clasa vizată
    
    # 2. Calcule pe Clase
    df_grupate = df.groupby('clasa_masina').agg({
        'venit_total_actual': 'sum',
        'durata_zile': 'mean' # Durata medie per clasă, doar pentru a fi afișată
    }).reset_index()
    
    # 3. Aplicarea Simulării
    df_simulat = df_grupate.copy()
    df_simulat['Venit Estimat Simulat'] = 0.0
    
    for index, row in df_simulat.iterrows():
        clasa = row['clasa_masina']
        venit_actual = row['venit_total_actual']
        
        # A. Impactul Prețului (Aplicat peste tot)
        # Venitul se modifică direct cu factorul de preț
        venit_dupa_pret = venit_actual * modificare_pret_factor
        
        # B. Impactul Cantității (Durata Medie/Volum) (Aplicat peste tot)
        # Presupunând că volumul (numărul de zile închiriate) se modifică
        venit_dupa_cantitate = venit_dupa_pret * modificare_durata_factor
        
        # C. Impactul Modalității de Prezentare (Aplicat DOAR clasei în focus)
        if clasa == clasa_focus:
            venit_final = venit_dupa_cantitate * FACTOR_FOCUS_PREZENTARE
        else:
            venit_final = venit_dupa_cantitate
            
        df_simulat.loc[index, 'Venit Estimat Simulat'] = venit_final

    # 4. Totaluri și Diferențe
    venit_actual_total = df_grupate['venit_total_actual'].sum()
    venit_estimat_total = df_simulat['Venit Estimat Simulat'].sum()
    diferenta_procent = (venit_estimat_total - venit_actual_total) / venit_actual_total * 100 if venit_actual_total else 0
    
    # 5. Graficul
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df_simulat['clasa_masina'], y=df_simulat['venit_total_actual'], name='Venit Actual', marker_color='#3498db'))
    fig.add_trace(go.Bar(x=df_simulat['clasa_masina'], y=df_simulat['Venit Estimat Simulat'], name='Venit Estimat Simulat', marker_color='#e74c3c'))
    
    titlu = f'Simulare Impact: Preț ({modificare_pret_procent:+.0f}%), Volum ({modificare_durata_procent:+.0f}%), Focus: {clasa_focus if clasa_focus else "Niciuna"}'
    fig.update_layout(title=titlu, xaxis_title='Clasă Mașină', yaxis_title='Venit Total (RON)', barmode='group', legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1))
    
    return fig, venit_actual_total, venit_estimat_total, diferenta_procent, df_simulat.set_index('clasa_masina')

# ============================================================================ 
# APLICAȚIA DASH
# ============================================================================ 

app = dash.Dash(__name__, title='Analiză Mașini')

# Definirea formatului pentru bani (RON) - CORECTAT FINAL V3
# Înlocuim `suffix` cu `symbol_suffix` conform erorii.
money_format = Format(
    precision=2, 
    scheme=Scheme.fixed, 
    group=Group.yes, 
    group_delimiter=',', 
    decimal_delimiter='.', 
    # CORECȚIA FINALĂ: Folosim `symbol_suffix` pentru textul personalizat (RON)
    symbol_suffix=u' RON' 
)

app.layout = html.Div([
    html.H1('Sistem de Asistare a Deciziilor - Închiriere Mașini', style={'textAlign': 'center', 'color': '#2c3e50', 'marginBottom': 30}),
    
    html.Div([
        html.H2('1. Ponderea Tipurilor/Subtipurilor de Mașini', style={'color': '#34495e'}),
        html.Div([dcc.Graph(id='grafic-pondere-tip', style={'width': '49%', 'display': 'inline-block'}), dcc.Graph(id='grafic-pondere-subtip', style={'width': '49%', 'display': 'inline-block'})], style={'display': 'flex', 'flexDirection': 'row', 'justifyContent': 'space-between'})
    ], style={'marginBottom': 40, 'padding': '20px', 'border': '1px solid #bdc3c7', 'borderRadius': '8px'}),
    
    html.Div([
        html.H2('2. Profitabilitatea Claselor de Mașini', style={'color': '#34495e'}),
        html.Label('Selectează Perioada:', style={'fontWeight': 'bold'}),
        dcc.DatePickerRange(
            id='date-picker-profitabilitate',
            start_date=df['data_inceput'].min(),
            end_date=df['data_inceput'].max(),
            display_format='DD/MM/YYYY',
            style={'marginLeft': '10px'}
        ),
        dcc.Graph(id='grafic-profitabilitate'),
        html.Div(id='tabel-profitabilitate', style={'marginTop': '20px'})
    ], style={'marginBottom': 40, 'padding': '20px', 'border': '1px solid #bdc3c7', 'borderRadius': '8px'}),
    
    html.Div([
        html.H2('3. Relația Profil Client - Tip Mașină', style={'color': '#34495e'}),
        dcc.Graph(id='grafic-varsta', style={'width': '49%', 'display': 'inline-block'}),
        dcc.Graph(id='grafic-venit', style={'width': '49%', 'display': 'inline-block'}),
        dcc.Graph(id='grafic-educatie'),
        dcc.Graph(id='grafic-civil')
    ], style={'marginBottom': 40, 'padding': '20px', 'border': '1px solid #bdc3c7', 'borderRadius': '8px'}),
    
    html.Div([
        html.H2('4. Estimarea Veniturilor Viitoare', style={'color': '#34495e'}),
        html.Label('Număr luni de predicție:', style={'fontWeight': 'bold'}),
        dcc.Slider(id='slider-luni', min=1, max=18, step=1, value=6, marks={i: str(i) for i in range(1, 19)}, className='mt-2'),
        dcc.Graph(id='grafic-predictie'),
        html.Div(id='info-predictie', style={'marginTop': '20px', 'padding': '15px', 'backgroundColor': '#ecf0f1', 'borderRadius': '6px'})
    ], style={'marginBottom': 40, 'padding': '20px', 'border': '1px solid #bdc3c7', 'borderRadius': '8px'}),
    
    # SECTIUNEA 5 MODIFICATA ȘI COMPLETATĂ
    html.Div([
        html.H2('5. Simulare Impact Modificare Atribute Produs (Preț, Cantitate, Prezentare)', style={'color': '#34495e', 'marginBottom': 20}),
        
        html.Div([
            # CONTROL 1: PREȚ
            html.Div([
                html.Label('Modificare Procentuală PREȚ (Aplicată global):'),
                dcc.Slider(id='slider-pret', min=-30, max=30, step=5, value=0, marks={i: f'{i:+d}%' for i in range(-30, 35, 5)})
            ], style={'width': '30%', 'display': 'inline-block', 'marginRight': '3%'}),
            
            # CONTROL 2: CANTITATE / DURATĂ (Volum)
            html.Div([
                html.Label('Modificare Procentuală VOLUM (Durată medie/Număr închirieri):'),
                dcc.Slider(id='slider-cantitate', min=-20, max=20, step=5, value=0, marks={i: f'{i:+d}%' for i in range(-20, 25, 5)})
            ], style={'width': '30%', 'display': 'inline-block', 'marginRight': '3%'}),
            
            # CONTROL 3: MODALITATE DE PREZENTARE (Focus Clasă)
            html.Div([
                html.Label('Focus Prezentare/Marketing (Clasa cu +5% boost):'),
                dcc.Dropdown(
                    id='dropdown-focus',
                    options=[{'label': i, 'value': i} for i in CLASE_MASINI],
                    value='Fără Focus',
                    clearable=False
                )
            ], style={'width': '30%', 'display': 'inline-block'})
            
        ], style={'marginBottom': 30, 'display': 'flex', 'justifyContent': 'space-between'}),
        
        dcc.Graph(id='grafic-simulare'),
        html.Div(id='info-simulare', style={'fontSize': 18, 'marginTop': 20, 'padding': '15px', 'backgroundColor': '#ecf0f1', 'borderRadius': '6px'})
    ], style={'marginBottom': 40, 'padding': '20px', 'border': '1px solid #bdc3c7', 'borderRadius': '8px'}),
    
], style={'padding': 40, 'fontFamily': 'Arial, sans-serif', 'backgroundColor': '#f8f9fa'})


# Callbacks
@app.callback([Output('grafic-pondere-tip', 'figure'), Output('grafic-pondere-subtip', 'figure')], [Input('grafic-pondere-tip', 'id')])
def update_pondere(_):
    return analiza_pondere_tipuri(df)

@app.callback([Output('grafic-profitabilitate', 'figure'), Output('tabel-profitabilitate', 'children')], [Input('date-picker-profitabilitate', 'start_date'), Input('date-picker-profitabilitate', 'end_date')])
def update_profitabilitate(start_date, end_date):
    if not start_date or not end_date:
        return go.Figure(), html.Div("Selectați o perioadă validă.")
        
    fig, tabel = analiza_profitabilitate_clase(df, start_date, end_date)
    
    # Coloane pentru tabelul de profitabilitate (Venit Total formatat)
    columns_table_2 = [
        {'name': 'Clasa Mașină', 'id': 'clasa_masina'},
        {'name': 'Număr Închirieri', 'id': 'numar_inchirieri', 'type': 'numeric'},
        {'name': 'Venit Total', 'id': 'venit_total', 'type': 'numeric', 'format': money_format},
        {'name': 'Venit Mediu', 'id': 'venit_mediu', 'type': 'numeric', 'format': money_format},
    ]

    tabel_component = DataTable(
        data=tabel.reset_index().to_dict('records'),
        columns=columns_table_2,
        style_cell={'textAlign': 'center', 'minWidth': '120px', 'padding': '10px'},
        style_header={'backgroundColor': '#2c3e50', 'color': 'white', 'fontWeight': 'bold'},
        sort_action="native"
    )
    return fig, tabel_component

@app.callback([Output('grafic-varsta', 'figure'), Output('grafic-venit', 'figure'), Output('grafic-educatie', 'figure'), Output('grafic-civil', 'figure')], [Input('grafic-varsta', 'id')])
def update_profil(_):
    return analiza_profil_client_masina(df)

@app.callback([Output('grafic-predictie', 'figure'), Output('info-predictie', 'children')], [Input('slider-luni', 'value')])
def update_predictie(luni):
    fig, predictii, luni_str = estimare_venituri_viitoare(df, luni)
    info_list = [html.Li(f'{luna}: {venit:,.2f} RON') for luna, venit in zip(luni_str, predictii)]
    info = html.Div([
        html.H4('Venituri Estimate (Proiecție Viitoare):', style={'color': '#e74c3c'}),
        html.Ul(info_list)
    ])
    return fig, info

@app.callback(
    [Output('grafic-simulare', 'figure'), Output('info-simulare', 'children')], 
    [Input('slider-pret', 'value'), Input('slider-cantitate', 'value'), Input('dropdown-focus', 'value')]
)
def update_simulare_complex(modificare_pret, modificare_durata, clasa_focus):
    
    focus = clasa_focus if clasa_focus != 'Fără Focus' else None
    
    fig, venit_actual, venit_estimat, diferenta_procent, tabel_clase = simulare_impact_complex(df, modificare_pret, modificare_durata, focus)
    
    culoare = 'green' if diferenta_procent > 0 else 'red'
    
    # Coloane pentru tabelul de simulare (Venit Total formatat)
    columns_table_5 = [
        {'name': 'Clasa Mașină', 'id': 'clasa_masina'},
        {'name': 'Durata Medie Zile', 'id': 'durata_zile', 'type': 'numeric', 'format': Format(precision=1, scheme=Scheme.fixed)},
        {'name': 'Venit Actual', 'id': 'venit_total_actual', 'type': 'numeric', 'format': money_format},
        {'name': 'Venit Estimat Simulat', 'id': 'Venit Estimat Simulat', 'type': 'numeric', 'format': money_format},
    ]
    
    tabel_component = DataTable(
        data=tabel_clase.reset_index().to_dict('records'),
        columns=columns_table_5,
        style_cell={'textAlign': 'center', 'minWidth': '120px', 'padding': '10px'},
        style_header={'backgroundColor': '#2c3e50', 'color': 'white', 'fontWeight': 'bold'},
        sort_action="native"
    )
    
    info = html.Div([
        html.H4('Rezumat Impact Global:', style={'marginTop': 15, 'color': '#34495e'}),
        html.P(f'Venit Actual Istoric Total: {venit_actual:,.2f} RON', style={'fontWeight': 'bold'}),
        html.P(f'Venit Estimat Simulat Total: {venit_estimat:,.2f} RON', style={'fontWeight': 'bold'}),
        html.P(f'Diferență Simulare Totală: {diferenta_procent:+.2f}%', style={'color': culoare, 'fontSize': 24, 'fontWeight': 'bold'}),
        html.H4('Impact Detaliat pe Clase:', style={'marginTop': 15, 'color': '#34495e'}),
        tabel_component
    ])

    
    return fig, info



if __name__ == '__main__':
    # Modificare: Rulăm serverul Dash pe portul 8050, care este standard pentru adresa locală.
    app.run(debug=True, port=8059)
