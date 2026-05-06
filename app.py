import streamlit as st
import pandas as pd
import os
import requests
import urllib.parse
import xml.etree.ElementTree as ET
import plotly.express as px

# --- CONFIGURATION ---
st.set_page_config(page_title="Ma Ludothèque Ultime", page_icon="🎲", layout="wide")

FICHIER_DATA = "mes_jeux.csv"
FICHIER_CATALOGUE = "catalogue_reference.csv"
DOSSIER_IMAGES = "images_jeux"

if not os.path.exists(DOSSIER_IMAGES):
    os.makedirs(DOSSIER_IMAGES)

# --- FONCTIONS TECHNIQUES ---

def telecharger_image(url, nom_jeu):
    """Télécharge l'image et retourne le chemin local."""
    if not url or str(url) == "nan" or not str(url).startswith("http"):
        return ""
    try:
        nom_propre = "".join(x for x in nom_jeu if x.isalnum())
        chemin = os.path.join(DOSSIER_IMAGES, f"{nom_propre}.jpg")
        if not os.path.exists(chemin):
            r = requests.get(url, timeout=10)
            if r.status_code == 200:
                with open(chemin, 'wb') as f:
                    f.write(r.content)
        return chemin
    except:
        return url

def chercher_bgg(nom):
    """Recherche sur BoardGameGeek."""
    try:
        res = requests.get(f"https://boardgamegeek.com/xmlapi2/search?type=boardgame&query={urllib.parse.quote(nom)}", timeout=10)
        root = ET.fromstring(res.content)
        bgg_id = root.find("item").get("id")
        res_d = requests.get(f"https://boardgamegeek.com/xmlapi2/thing?id={bgg_id}", timeout=10)
        g = ET.fromstring(res_d.content).find("item")
        
        img = g.find("image").text if g.find("image") is not None else ""
        return {
            "Nom": g.find(".//name[@type='primary']").get("value"),
            "Joueurs_min": g.find("minplayers").get("value"),
            "Joueurs_max": g.find("maxplayers").get("value"),
            "Duree": g.find("playingtime").get("value"),
            "Image": img
        }
    except: return None

# --- INITIALISATION DES DONNÉES ---

if not os.path.exists(FICHIER_CATALOGUE):
    data_initiale = [
        ["7 Wonders Duel", "Duo", 2, 2, 30, "https://cf.geekdo-images.com/3u9Zp_S_999S3mCBa-InXg__thumb/img/pic3376065.jpg"],
        ["Catan", "Stratégie", 3, 4, 90, "https://cf.geekdo-images.com/pic2419339.jpg"],
        ["Skyjo", "Famille", 2, 8, 30, "https://cf.geekdo-images.com/pic3834316.jpg"],
        ["Azul", "Famille", 2, 4, 45, "https://cf.geekdo-images.com/pic3718274.jpg"]
    ]
    pd.DataFrame(data_initiale, columns=["Nom", "Type", "Joueurs_min", "Joueurs_max", "Duree", "Image"]).to_csv(FICHIER_CATALOGUE, index=False)

def charger_csv(f):
    if os.path.exists(f): 
        df = pd.read_csv(f)
        return df.dropna(subset=['Nom']) # Supprime les lignes fantômes sans nom
    return pd.DataFrame(columns=["Nom", "Type", "Joueurs_min", "Joueurs_max", "Duree", "Image"])

df_col = charger_csv(FICHIER_DATA)
df_cat = charger_csv(FICHIER_CATALOGUE)

# --- NAVIGATION ---
menu = st.sidebar.radio("Menu", ["🔍 Ma Collection", "➕ Ajouter un jeu", "📊 Statistiques"])

# --- ONGLET 1 : MA COLLECTION ---
if menu == "🔍 Ma Collection":
    st.header("🗄️ Ma Collection")
    
    if st.sidebar.button("🗑️ Vider toute la liste"):
        if os.path.exists(FICHIER_DATA):
            os.remove(FICHIER_DATA)
            st.rerun()

    if df_col.empty:
        st.info("Aucun jeu dans la collection.")
    else:
        for idx, j in df_col.iterrows():
            with st.container():
                c1, c2, c3 = st.columns([1, 3, 1])
                
                # Affichage Image
                img_path = str(j['Image'])
                if os.path.exists(img_path):
                    c1.image(img_path, width=120)
                elif img_path.startswith("http"):
                    c1.image(img_path, width=120)
                else:
                    c1.warning("Pas d'image")

                c2.subheader(j['Nom'])
                c2.write(f"**{j['Type']}** | 👥 {j['Joueurs_min']}-{j['Joueurs_max']} | ⏳ {j['Duree']} min")
                
                if c3.button("🗑️", key=f"del_{idx}"):
                    df_col = df_col.drop(idx)
                    df_col.to_csv(FICHIER_DATA, index=False)
                    st.rerun()
                st.divider()

# --- ONGLET 2 : AJOUTER (LES 3 MÉTHODES) ---
elif menu == "➕ Ajouter un jeu":
    st.header("➕ Ajouter à ma collection")
    
    tab1, tab2, tab3 = st.tabs(["📚 Depuis le Stock", "🌐 Recherche Internet (BGG)", "✍️ Saisie Manuelle"])
    
    # MÉTHODE 1 : LE STOCK
    with tab1:
        options = df_cat[~df_cat['Nom'].isin(df_col['Nom'].tolist())]
        choix = st.selectbox("Jeux disponibles dans le stock", ["---"] + options['Nom'].tolist())
        if choix != "---":
            item = options[options['Nom'] == choix].iloc[0].to_dict()
            st.image(item['Image'], width=150)
            if st.button("Ajouter ce jeu"):
                item['Image'] = telecharger_image(item['Image'], item['Nom'])
                df_col = pd.concat([df_col, pd.DataFrame([item])], ignore_index=True)
                df_col.to_csv(FICHIER_DATA, index=False)
                st.success("Ajouté !")
                st.rerun()

    # MÉTHODE 2 : BGG
    with tab2:
        nom_rech = st.text_input("Chercher un titre sur BoardGameGeek")
        if st.button("Lancer la recherche"):
            res = chercher_bgg(nom_rech)
            if res:
                st.image(res['Image'], width=150)
                st.session_state.temp_bgg = res
            else: st.error("Jeu non trouvé.")
        
        if 'temp_bgg' in st.session_state:
            res = st.session_state.temp_bgg
            res['Type'] = st.selectbox("Style du jeu", ["Famille", "Ambiance", "Stratégie", "Expert", "Duo"], key="bgg_type")
            if st.button("Importer"):
                res['Image'] = telecharger_image(res['Image'], res['Nom'])
                df_col = pd.concat([df_col, pd.DataFrame([res])], ignore_index=True)
                df_col.to_csv(FICHIER_DATA, index=False)
                del st.session_state.temp_bgg
                st.rerun()

    # MÉTHODE 3 : MANUELLE (Ton retour !)
    with tab3:
        st.subheader("Créer une fiche de A à Z")
        with st.form("form_manuel"):
            m_nom = st.text_input("Nom du jeu")
            m_type = st.selectbox("Type", ["Ambiance", "Famille", "Stratégie", "Expert", "Duo", "Enfant"])
            col_j1, col_j2 = st.columns(2)
            m_jmin = col_j1.number_input("Joueurs Min", value=2)
            m_jmax = col_j2.number_input("Joueurs Max", value=4)
            m_duree = st.number_input("Durée estimée (min)", value=30)
            st.info("💡 Pour l'image, nomme ton fichier '" + "".join(x for x in m_nom if x.isalnum()) + ".jpg' dans le dossier images_jeux")
            
            if st.form_submit_button("Enregistrer manuellement"):
                if m_nom:
                    nouveau = {
                        "Nom": m_nom, "Type": m_type, "Joueurs_min": m_jmin, 
                        "Joueurs_max": m_jmax, "Duree": m_duree, "Image": ""
                    }
                    df_col = pd.concat([df_col, pd.DataFrame([nouveau])], ignore_index=True)
                    df_col.to_csv(FICHIER_DATA, index=False)
                    st.success("Jeu enregistré !")
                    st.rerun()

# --- ONGLET 3 : STATS ---
else:
    st.header("📊 Statistiques")
    if not df_col.empty:
        st.plotly_chart(px.pie(df_col, names='Type', hole=0.4, title="Répartition de la ludothèque"))
        st.metric("Total de jeux", len(df_col))
    else:
        st.warning("Collection vide.")