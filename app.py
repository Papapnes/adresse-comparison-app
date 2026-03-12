import streamlit as st
import pandas as pd
import re
from io import BytesIO

# ==============================
# Configuration page
# ==============================
st.set_page_config(page_title="Comparaison d'Adresses", layout="wide")

st.title("🏠 Comparaison d'Adresses Automatisée")
st.write(
    "Chargez un fichier CSV contenant deux colonnes d'adresses afin d'identifier "
    "les différences après normalisation, les différences de numéros, "
    "et les cas strictement différents."
)

# ==============================
# Fonctions Helper
# ==============================
def normalize_address(address):
    if pd.isna(address):
        return ""

    address = str(address).lower()
    address = re.sub(r"[.,;:]", "", address)
    address = re.sub(
        r"\b(rue|avenue|boul|boulevard|st|saint|ste|sainte|chemin|apt|appartement|app|suite|etage)\b",
        "",
        address
    )
    address = re.sub(r"\s+", " ", address).strip()
    return address


def get_numbers_as_set(address):
    if pd.isna(address):
        return tuple()

    numbers_found = re.findall(r"\b\d+(?:-\d+)*\b", str(address))

    processed_numbers = []
    for num_str in numbers_found:
        if "-" in num_str:
            processed_numbers.extend([int(n) for n in num_str.split("-")])
        else:
            processed_numbers.append(int(num_str))

    return tuple(sorted(set(processed_numbers)))


def get_words_as_set(normalized_address):
    if pd.isna(normalized_address) or not str(normalized_address).strip():
        return set()

    words = [
        word for word in str(normalized_address).split()
        if not word.isdigit() and not re.fullmatch(r"\d+(?:-\d+)*", word)
    ]
    return set(words)


def to_csv_download(df):
    return df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")


# ==============================
# Upload fichier
# ==============================
uploaded_file = st.file_uploader("📤 Choisissez un fichier CSV", type=["csv"])

if uploaded_file is not None:
    try:
        df_address = pd.read_csv(uploaded_file)
    except Exception:
        df_address = pd.read_csv(uploaded_file, sep=";")

    st.success("✅ Fichier chargé avec succès")

    st.subheader("Aperçu des données")
    st.dataframe(df_address.head(20), use_container_width=True)

    # ==============================
    # Sélection des colonnes
    # ==============================
    st.subheader("Sélection des colonnes à comparer")

    columns = df_address.columns.tolist()

    col1, col2 = st.columns(2)

    with col1:
        col_rue = st.selectbox(
            "Colonne Adresse 1",
            options=columns,
            index=columns.index("Rue") if "Rue" in columns else 0
        )

    with col2:
        col_donorbox = st.selectbox(
            "Colonne Adresse 2",
            options=columns,
            index=columns.index("adresse_donorbox") if "adresse_donorbox" in columns else 0
        )

    if st.button("🚀 Lancer l'analyse", type="primary"):

        temp = df_address.copy()

        temp["Adresse_1_normalized"] = temp[col_rue].apply(normalize_address)
        temp["Adresse_2_normalized"] = temp[col_donorbox].apply(normalize_address)

        temp["Adresse_1_numbers"] = temp[col_rue].apply(get_numbers_as_set)
        temp["Adresse_2_numbers"] = temp[col_donorbox].apply(get_numbers_as_set)

        temp["Adresse_1_words"] = temp["Adresse_1_normalized"].apply(get_words_as_set)
        temp["Adresse_2_words"] = temp["Adresse_2_normalized"].apply(get_words_as_set)

        st.header("1️⃣ Adresses différentes après normalisation")

        temp["adresses_differentes"] = (
            temp["Adresse_1_normalized"] != temp["Adresse_2_normalized"]
        )

        different_addresses = temp[temp["adresses_differentes"]].copy()

        st.write(f"**Nombre de lignes :** {len(different_addresses)}")
        st.dataframe(
            different_addresses[
                [col_rue, col_donorbox, "Adresse_1_normalized", "Adresse_2_normalized"]
            ],
            use_container_width=True
        )

        st.download_button(
            label="⬇️ Télécharger les adresses différentes",
            data=to_csv_download(different_addresses),
            file_name="adresses_differentes_normalisees.csv",
            mime="text/csv"
        )

        st.header("2️⃣ Adresses où les numéros sont différents")

        different_by_numbers_only = temp[
            temp["Adresse_1_numbers"] != temp["Adresse_2_numbers"]
        ].copy()

        st.write(f"**Nombre de lignes :** {len(different_by_numbers_only)}")
        st.dataframe(
            different_by_numbers_only[
                [col_rue, col_donorbox, "Adresse_1_numbers", "Adresse_2_numbers"]
            ],
            use_container_width=True
        )

        st.download_button(
            label="⬇️ Télécharger les adresses avec numéros différents",
            data=to_csv_download(different_by_numbers_only),
            file_name="adresses_numeros_differents.csv",
            mime="text/csv"
        )

        st.header("3️⃣ Adresses strictement différentes")

        no_common_words_condition = temp.apply(
            lambda row: len(row["Adresse_1_words"].intersection(row["Adresse_2_words"])) == 0,
            axis=1
        )

        totally_different_numbers_condition = temp.apply(
            lambda row: len(set(row["Adresse_1_numbers"]).intersection(set(row["Adresse_2_numbers"]))) == 0,
            axis=1
        )

        strict_diff = temp[
            no_common_words_condition & totally_different_numbers_condition
        ].copy()

        st.write(f"**Nombre de lignes :** {len(strict_diff)}")
        st.dataframe(
            strict_diff[
                [
                    col_rue,
                    col_donorbox,
                    "Adresse_1_words",
                    "Adresse_2_words",
                    "Adresse_1_numbers",
                    "Adresse_2_numbers"
                ]
            ],
            use_container_width=True
        )

        st.download_button(
            label="⬇️ Télécharger les adresses strictement différentes",
            data=to_csv_download(strict_diff),
            file_name="adresses_strictement_differentes.csv",
            mime="text/csv"
        )

        st.header("4️⃣ Résumé global")

        c1, c2, c3 = st.columns(3)
        c1.metric("Différences normalisées", len(different_addresses))
        c2.metric("Numéros différents", len(different_by_numbers_only))
        c3.metric("Critère strict", len(strict_diff))

else:
    st.info("Veuillez charger un fichier CSV pour commencer l'analyse.")