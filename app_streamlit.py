import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from sklearn.linear_model import LinearRegression

# Configurare pagină
st.set_page_config(page_title="Dashboard închirieri auto - DSS", layout="wide")
st.title("Dashboard Streamlit — Tema 2 DSS")
st.write("Încarcă fișierul Excel cu baza de date a închirierilor pentru a porni analiza.")

# Upload fișier Excel
uploaded_file = st.file_uploader("Fișier Excel", type=["xlsx"])

if uploaded_file is not None:
    # Citire + preprocesare
    df = pd.read_excel(uploaded_file)

    # Conversie coloane de dată
    for col in ["data_inceput", "data_sfarsit"]:
        df[col] = pd.to_datetime(df[col])

    # Durata închirierii în zile
    df["zile_inchiriere"] = (df["data_sfarsit"] - df["data_inceput"]).dt.days

    # ==== PREVIEW DATE BRUTE ====
    st.subheader("📋 Previzualizare date brute")
    st.dataframe(df)

    # ==== FILTRE (C3) – în sidebar ====
    st.sidebar.header("🔍 Filtre")

    tip_options = sorted(df["tip_masina"].unique().tolist())
    tip_select = st.sidebar.multiselect(
        "Tip mașină", tip_options, default=tip_options
    )

    clasa_options = sorted(df["clasa_masina"].unique().tolist())
    clasa_select = st.sidebar.multiselect(
        "Clasă mașină", clasa_options, default=clasa_options
    )

    varsta_min, varsta_max = int(df["varsta_client"].min()), int(df["varsta_client"].max())
    varsta_range = st.sidebar.slider(
        "Interval vârstă client",
        varsta_min, varsta_max,
        (varsta_min, varsta_max)
    )

    venit_min, venit_max = int(df["venit_client"].min()), int(df["venit_client"].max())
    venit_range = st.sidebar.slider(
        "Interval venit client",
        venit_min, venit_max,
        (venit_min, venit_max)
    )

    # Aplicare filtre
    df_filtrat = df[df["tip_masina"].isin(tip_select)]
    df_filtrat = df_filtrat[df_filtrat["clasa_masina"].isin(clasa_select)]
    df_filtrat = df_filtrat[
        (df_filtrat["varsta_client"].between(varsta_range[0], varsta_range[1])) &
        (df_filtrat["venit_client"].between(venit_range[0], venit_range[1]))
    ]

    st.subheader("📊 Date filtrate")
    st.dataframe(df_filtrat)

    # ==== KPI / DESCRIPTIVE ANALYTICS (C2) ====
    st.subheader("📌 Indicatori cheie")

    col1, col2, col3 = st.columns(3)
    col1.metric("Număr închirieri", len(df_filtrat))

    pret_mediu = df_filtrat["pret_pe_zi"].mean()
    col2.metric("Preț mediu / zi", f"{pret_mediu:.2f} RON")

    venit_total = (df_filtrat["pret_pe_zi"] * df_filtrat["zile_inchiriere"]).sum()
    col3.metric("Venit total estimat", f"{venit_total:,.0f} RON")

    # ==== GRAFICE (C2 – bar charts, diagrame structurale) ====
    st.subheader("📈 Vizualizări grafice")

    c1, c2 = st.columns(2)
    with c1:
        # Număr închirieri pe tip de mașină
        fig_tip = px.bar(
            df_filtrat.groupby("tip_masina")["id_inchiriere"].count().reset_index(),
            x="tip_masina",
            y="id_inchiriere",
            title="Număr închirieri pe tip de mașină"
        )
        st.plotly_chart(fig_tip, use_container_width=True)

    with c2:
        # Pondere pe clase de mașini
        fig_clasa = px.pie(
            df_filtrat,
            names="clasa_masina",
            title="Pondere pe clase de mașini"
        )
        st.plotly_chart(fig_clasa, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        # Distribuția prețului / zi
        fig_pret = px.histogram(
            df_filtrat,
            x="pret_pe_zi",
            nbins=20,
            title="Distribuția prețului / zi"
        )
        st.plotly_chart(fig_pret, use_container_width=True)

    with c4:
        # Distribuția vârstei în funcție de tipul mașinii
        fig_varsta = px.box(
            df_filtrat,
            x="tip_masina",
            y="varsta_client",
            title="Distribuția vârstei pe tip de mașină"
        )
        st.plotly_chart(fig_varsta, use_container_width=True)

    # ==== MODEL PREDICTIV (C2 – predictive analytics) ====
    st.subheader("🤖 Model predictiv: estimarea prețului estimat / zi")

    if len(df_filtrat) >= 20:
        model_df = df_filtrat.copy()

        # Selectăm feature-urile relevante
        features = ["varsta_client", "venit_client", "zile_inchiriere", "clasa_masina"]
        model_df = model_df[features + ["pret_estimat_pe_zi"]].dropna()

        # One-hot encoding pentru clasa_masina
        model_df = pd.get_dummies(model_df, columns=["clasa_masina"], drop_first=True)

        X = model_df.drop(columns=["pret_estimat_pe_zi"])
        y = model_df["pret_estimat_pe_zi"]

        model = LinearRegression()
        model.fit(X, y)

        st.write(
            "Modelul estimează `pret_estimat_pe_zi` în funcție de vârsta clientului, "
            "venitul clientului, durata închirierii și clasa mașinii."
        )

        st.markdown("#### Simulează o nouă închiriere")

        i1, i2, i3, i4 = st.columns(4)
        in_varsta = i1.number_input("Vârstă client", 18, 80, 35)
        in_venit = i2.number_input("Venit lunar client (RON)", 1000, 20000, 5000, step=500)
        in_zile = i3.number_input("Număr zile închiriere", 1, 60, 7)
        in_clasa = i4.selectbox("Clasă mașină", sorted(df["clasa_masina"].unique()))

        # Construim vectorul de input
        input_data = {
            "varsta_client": [in_varsta],
            "venit_client": [in_venit],
            "zile_inchiriere": [in_zile],
        }

        for col in X.columns:
            if col.startswith("clasa_masina_"):
                input_data[col] = [1 if col.endswith(in_clasa) else 0]

        X_new = pd.DataFrame(input_data)
        X_new = X_new.reindex(columns=X.columns, fill_value=0)

        pred_pret = model.predict(X_new)[0]
        st.success(f"Preț estimat / zi pentru această configurație: **{pred_pret:.2f} RON**")
    else:
        st.info("Avem prea puține înregistrări după filtrare (minim 20) pentru a antrena un model predictiv.")

else:
    st.info("Încarcă fișierul Excel pentru a începe analiza.")
