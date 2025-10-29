"""
Script pentru generarea unei baze de date de test cu închirieri de mașini.
Rulează acest script ÎNTEA de aplicația principală pentru a crea fișierul Excel.
Modificat pentru a genera date istorice cu un trend de creștere a închirierilor.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import os

# Setăm seed pentru reproducibilitate
np.random.seed(42)
random.seed(42)

# Configurări
NUM_INCHIRIERI = 500  # Creștem numărul de închirieri pentru o regresie mai robustă
FACTOR_CRESTERE_ESTIMAT = 1.50 # Păstrăm acest factor pentru coloana 'pret_estimat_pe_zi'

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
DATA_SFARSIT_PERIOADA = datetime(2025, 10, 31) # Setăm sfârșitul la Oct 2025
DATA_INCEPUT_PERIOADA = DATA_SFARSIT_PERIOADA - timedelta(days=540)  # ~18 luni

def genereaza_data_random_cu_trend(start_date, end_date):
    """
    Generează o dată aleatoare cu o probabilitate mai mare pentru datele mai recente.
    Simulează un trend crescător al închirierilor în timp.
    """
    delta = end_date - start_date
    
    # Creează un array de zile de la 0 la delta.days
    days_array = np.arange(delta.days + 1)
    
    # Aplică o distribuție pătratică pentru a favoriza zilele mai mari (mai recente)
    # Aici folosim o funcție simplă de creștere: probabilitatea crește liniar cu timpul
    weights = days_array  # Probabilitatea este proporțională cu numărul de zile
    probabilities = weights / np.sum(weights)
    
    # Selectează un număr de zile pe baza probabilităților
    random_days = np.random.choice(days_array, p=probabilities)
    
    return start_date + timedelta(days=int(random_days))


def genereaza_durata_random():
    """Generează o durată de închiriere realistă (1-21 zile)."""
    durate = [1, 2, 3, 5, 7, 10, 14, 21]
    probabilitati = [0.1, 0.1, 0.1, 0.1, 0.2, 0.2, 0.1, 0.1]
    return np.random.choice(durate, p=probabilitati)

def genereaza_baza_date():
    """Generează baza de date completă cu închirieri, inclusiv prețul estimat."""
    
    print("🚗 Generare bază de date pentru închirieri mașini...")
    print(f"📊 Număr închirieri: {NUM_INCHIRIERI}")
    
    date_generare = []
    
    for i in range(1, NUM_INCHIRIERI + 1):
        tip_masina = random.choice(TIPURI_MASINI)
        subtip_masina = random.choice(SUBTIPURI[tip_masina])
        
        # Clasa mașinii (corelată cu subtipul)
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
        
        # Profil client (rămâne același)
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
        
        # Adaugă rândul
        date_generare.append({
            'id_inchiriere': f'INK{i:04d}',
            'tip_masina': tip_masina,
            'subtip_masina': subtip_masina,
            'clasa_masina': clasa_masina,
            'pret_pe_zi': pret_pe_zi,
            'pret_estimat_pe_zi': pret_estimat_pe_zi,
            'data_inceput': data_inceput.strftime('%Y-%m-%d'),
            'data_sfarsit': data_sfarsit_inchiriere.strftime('%Y-%m-%d'),
            'varsta_client': varsta_client,
            'venit_client': venit_client,
            'educatie_client': educatie_client,
            'stare_civila': stare_civila
        })
    
    return pd.DataFrame(date_generare)

def salveaza_excel(df, cale_fisier='data/baza_date_inchirieri.xlsx'):
    """Salvează DataFrame-ul ca fișier Excel."""
    os.makedirs('data', exist_ok=True)
    df.to_excel(cale_fisier, index=False, engine='openpyxl')
    print(f"\n✅ Baza de date salvată cu succes: {cale_fisier}")
    print(f"📈 Total rânduri: {len(df)}")

def afiseaza_statistici(df):
    """Afișează statistici despre datele generate."""
    
    print("\n" + "="*60)
    print("📊 STATISTICI BAZĂ DE DATE GENERATĂ")
    print("="*60)
    
    print("\n🚗 Distribuție tipuri mașini:")
    print(df['tip_masina'].value_counts().to_string())
    
    print("\n💰 Distribuție clase mașini:")
    print(df['clasa_masina'].value_counts().to_string())
    
    print("\n📅 Interval date:")
    df_temp = pd.DataFrame()
    df_temp['data_inceput'] = pd.to_datetime(df['data_inceput'])
    print(f" Prima închiriere: {df_temp['data_inceput'].min()}")
    print(f" Ultima închiriere: {df_temp['data_inceput'].max()}")
    
    print("\n👥 Profil clienți:")
    print(f" Vârstă medie: {df['varsta_client'].mean():.1f} ani")
    print(f" Venit mediu: {df['venit_client'].mean():.0f} RON")
    
    # Calculează statistici venituri
    df_temp['data_sfarsit'] = pd.to_datetime(df['data_sfarsit'])
    df_temp['durata'] = (df_temp['data_sfarsit'] - df_temp['data_inceput']).dt.days
    
    # Venit Actual (bazat pe pret_pe_zi)
    df_temp['venit_total_actual'] = df['pret_pe_zi'] * df_temp['durata']
    
    # NOU: Venit Estimat (bazat pe pret_estimat_pe_zi)
    df_temp['venit_total_estimat'] = df['pret_estimat_pe_zi'] * df_temp['durata']
    
    print("\n💵 Statistici venituri:")
    print(f" Venit total (Actual): {df_temp['venit_total_actual'].sum():,.2f} RON")
    print(f" Venit mediu per închiriere: {df_temp['venit_total_actual'].mean():.2f} RON")
    print(f" Durată medie închiriere: {df_temp['durata'].mean():.1f} zile")
    
    # Afișarea noilor statistici estimate
    venit_actual = df_temp['venit_total_actual'].sum()
    venit_estimat = df_temp['venit_total_estimat'].sum()
    
    diferenta_procentuala = ((venit_estimat / venit_actual) - 1) * 100 if venit_actual else 0

    print(f" Venit total (Estimat): {venit_estimat:,.2f} RON")
    print(f" Diferență Estimat vs Actual: +{diferenta_procentuala:.2f}%")
    
    print("\n" + "="*60)

def main():
    """Funcția principală."""
    print("\n" + "🎯"*30)
    print("   GENERATOR BAZĂ DE DATE - SISTEM ÎNCHIRIERI MAȘINI")
    print("🎯"*30 + "\n")
    
    df = genereaza_baza_date()
    salveaza_excel(df)
    afiseaza_statistici(df)
    
    print("\n✨ Generare completă! Poți rula acum aplicația principală (app.py)")
    print("\n💡 Comanda: python generate_data.py\n")

if __name__ == '__main__':
    main()
