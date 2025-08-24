import streamlit as st
import os
import pandas as pd
from datetime import datetime
import io
import base64
import plotly.express as px

# -----------------------------
# CONFIGURATION GÉNÉRALE
# -----------------------------
st.set_page_config(page_title="KZ NUTRITION — ERP", layout="wide", page_icon="💪")
IMAGE_DIR = "images"
os.makedirs(IMAGE_DIR, exist_ok=True)

# -----------------------------
# INITIALISATION SESSION
# -----------------------------
if "produits" not in st.session_state:
    st.session_state.produits = []  # liste de dicts {id, nom, categorie, prix, stock, description, image}
if "ventes" not in st.session_state:
    st.session_state.ventes = []    # liste de dicts {id, produit, client, quantite, total, date}
if "clients" not in st.session_state:
    st.session_state.clients = []   # liste de dicts {id, nom, tel, email, type}
if "next_ids" not in st.session_state:
    st.session_state.next_ids = {"produit": 1, "client": 1, "vente": 1}

# -----------------------------
# STYLE
# -----------------------------
st.markdown(
    """
    <style>
    /* Buttons hover */
    .stButton>button:hover { transform: scale(1.02); transition: 0.15s }
    .card { padding: 12px; border-radius: 10px; background: #ffffff; box-shadow: 0 4px 8px rgba(0,0,0,0.04); }
    </style>
    """,
    unsafe_allow_html=True,
)

# -----------------------------
# UTILITAIRES
# -----------------------------

def get_produit_by_id(pid):
    for p in st.session_state.produits:
        if p["id"] == pid:
            return p
    return None


def get_client_by_id(cid):
    for c in st.session_state.clients:
        if c["id"] == cid:
            return c
    return None


def save_image(uploaded_file):
    if not uploaded_file:
        return None
    path = os.path.join(IMAGE_DIR, uploaded_file.name)
    with open(path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return path


def df_to_csv_bytes(df):
    return df.to_csv(index=False).encode('utf-8')

# -----------------------------
# NAVIGATION (sidebar)
# -----------------------------

menu = st.sidebar.selectbox("📌 Navigation", [
    "🏠 Accueil",
    "📦 Produits",
    "🛒 Ventes",
    "👥 Clients",
    "📊 Rapports",
    "⚙️ Export / Import"
])

# Quick KPIs in sidebar
st.sidebar.markdown("---")
st.sidebar.metric("Produits", len(st.session_state.produits))
st.sidebar.metric("Clients", len(st.session_state.clients))
st.sidebar.metric("Ventes", len(st.session_state.ventes))

# -----------------------------
# PAGE ACCUEIL
# -----------------------------
if menu == "🏠 Accueil":
    st.title("💪 KZ NUTRITION — ERP Gym & Compléments")
    st.write("Bienvenue dans l'ERP de KZ NUTRITION. Utilise le menu à gauche pour gérer produits, ventes et clients.")

    col1, col2, col3 = st.columns(3)
    with col1:
        ca_total = sum([v['total'] for v in st.session_state.ventes]) if st.session_state.ventes else 0
        st.metric("💰 Chiffre d'affaires total", f"{ca_total} DZD")
    with col2:
        st.metric("📦 Stock total", sum([p['stock'] for p in st.session_state.produits]) if st.session_state.produits else 0)
    with col3:
        top_prod = None
        if st.session_state.ventes:
            dfv = pd.DataFrame(st.session_state.ventes)
            top_prod = dfv.groupby('produit')['quantite'].sum().idxmax()
        st.metric("🔥 Top produit", top_prod if top_prod else "—")

    st.markdown("---")
    st.subheader("Dernières ventes")
    if st.session_state.ventes:
        st.dataframe(pd.DataFrame(st.session_state.ventes).sort_values('date', ascending=False).head(10))
    else:
        st.info("Aucune vente enregistrée pour le moment.")

# -----------------------------
# GESTION PRODUITS
# -----------------------------
elif menu == "📦 Produits":
    st.title("📦 Gestion des Produits")

    # Ajout produit
    with st.form("ajout_produit", clear_on_submit=True):
        st.subheader("➕ Ajouter un produit")
        c1, c2 = st.columns(2)
        with c1:
            nom = st.text_input("Nom du produit")
            categorie = st.selectbox("Catégorie", ["Protéine", "Créatine", "BCAA", "Pré-workout", "Accessoire", "Autre"])
            prix = st.number_input("Prix (DZD)", min_value=0.0, step=100.0)
        with c2:
            stock = st.number_input("Stock initial", min_value=0, step=1)
            description = st.text_area("Description", height=80)
            image_file = st.file_uploader("Image du produit", type=["jpg", "jpeg", "png"], key="upload_prod")

        submitted = st.form_submit_button("Ajouter le produit")
        if submitted:
            if not nom:
                st.error("Le nom du produit est requis.")
            else:
                image_path = save_image(image_file)
                pid = st.session_state.next_ids['produit']
                st.session_state.next_ids['produit'] += 1
                st.session_state.produits.append({
                    "id": pid,
                    "nom": nom,
                    "categorie": categorie,
                    "prix": float(prix),
                    "stock": int(stock),
                    "description": description,
                    "image": image_path
                })
                st.success(f"Produit '{nom}' ajouté ✅")

    st.markdown("---")

    # Recherche / filtre
    st.subheader("📋 Liste des produits")
    filt_categ = st.selectbox("Filtrer par catégorie", ["Toutes"] + sorted(list({p['categorie'] for p in st.session_state.produits})) )
    search = st.text_input("Recherche (nom)")

    produits_aff = st.session_state.produits
    if filt_categ and filt_categ != "Toutes":
        produits_aff = [p for p in produits_aff if p['categorie'] == filt_categ]
    if search:
        produits_aff = [p for p in produits_aff if search.lower() in p['nom'].lower()]

    for produit in produits_aff:
        with st.container():
            c1, c2, c3 = st.columns([1, 4, 1])
            with c1:
                if produit['image'] and os.path.exists(produit['image']):
                    st.image(produit['image'], width=100)
                else:
                    st.image("https://via.placeholder.com/100", width=100)
            with c2:
                st.markdown(f"### {produit['nom']} — `{produit['categorie']}`")
                st.write(produit.get('description',''))
                st.write(f"💰 {produit['prix']} DZD  |  📦 Stock : {produit['stock']}")
                if produit['stock'] <= 5:
                    st.warning("⚠️ Stock faible — pense à réapprovisionner !")
            with c3:
                if st.button("🖊️ Modifier", key=f"edit_{produit['id']}"):
                    st.session_state['edit_produit'] = produit['id']
                if st.button("❌ Supprimer", key=f"del_{produit['id']}"):
                    st.session_state.produits = [p for p in st.session_state.produits if p['id'] != produit['id']]
                    st.success("Produit supprimé ✅")
                    st.rerun()

    # Formulaire de modification si demandé
    if 'edit_produit' in st.session_state:
        pid = st.session_state['edit_produit']
        prod = get_produit_by_id(pid)
        if prod:
            st.markdown("---")
            st.subheader(f"✏️ Modifier: {prod['nom']}")
            with st.form("form_edit_prod"):
                nom2 = st.text_input("Nom", value=prod['nom'])
                categorie2 = st.selectbox("Catégorie", ["Protéine", "Créatine", "BCAA", "Pré-workout", "Accessoire", "Autre"], index=0)
                prix2 = st.number_input("Prix (DZD)", value=prod['prix'])
                stock2 = st.number_input("Stock", value=prod['stock'], step=1)
                descr2 = st.text_area("Description", value=prod.get('description',''))
                img2 = st.file_uploader("Changer l'image (optionnel)", type=["jpg","jpeg","png"], key=f"edit_img_{pid}")
                save_edit = st.form_submit_button("Enregistrer les modifications")
                cancel = st.form_submit_button("Annuler", on_click=lambda: st.session_state.pop('edit_produit', None))
                if save_edit:
                    prod['nom'] = nom2
                    prod['categorie'] = categorie2
                    prod['prix'] = float(prix2)
                    prod['stock'] = int(stock2)
                    prod['description'] = descr2
                    if img2:
                        prod['image'] = save_image(img2)
                    st.success("Modifications enregistrées ✅")
                    st.session_state.pop('edit_produit', None)
                    st.rerun()

# -----------------------------
# GESTION VENTES
# -----------------------------
elif menu == "🛒 Ventes":
    st.title("🛒 Gestion des Ventes")

    if not st.session_state.produits:
        st.warning("Aucun produit disponible. Ajoute des produits d'abord.")
    else:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Enregistrer une vente")
            produits_noms = [f"{p['id']} - {p['nom']} (stock: {p['stock']})" for p in st.session_state.produits]
            sel = st.selectbox("Produit", produits_noms)
            pid = int(sel.split(' - ')[0])
            quantite = st.number_input("Quantité", min_value=1, step=1, value=1)
            clients_options = [f"{c['id']} - {c['nom']}" for c in st.session_state.clients]
            client_sel = st.selectbox("Client (optionnel)", ["0 - Client invité"] + clients_options)
            if st.button("✅ Enregistrer la vente"):
                produit = get_produit_by_id(pid)
                if quantite > produit['stock']:
                    st.error("⚠️ Stock insuffisant pour cette vente")
                else:
                    produit['stock'] -= int(quantite)
                    total = float(quantite) * float(produit['prix'])
                    vid = st.session_state.next_ids['vente']
                    st.session_state.next_ids['vente'] += 1
                    client_id = int(client_sel.split(' - ')[0]) if client_sel != "0 - Client invité" else None
                    st.session_state.ventes.append({
                        'id': vid,
                        'produit': produit['nom'],
                        'produit_id': produit['id'],
                        'client_id': client_id,
                        'quantite': int(quantite),
                        'total': total,
                        'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    })
                    st.success(f"Vente enregistrée: {produit['nom']} x{quantite} — Total {total} DZD")

        with c2:
            st.subheader("Historique / Factures")
            if st.session_state.ventes:
                dfv = pd.DataFrame(st.session_state.ventes).sort_values('date', ascending=False)
                st.dataframe(dfv)
                # Export CSV
                csv_bytes = df_to_csv_bytes(dfv)
                st.download_button("⬇️ Télécharger l'historique (CSV)", data=csv_bytes, file_name="ventes_kznutrition.csv", mime='text/csv')
                # Simple facture téléchargeable pour la dernière vente
                last = dfv.iloc[0]
                buffer = io.StringIO()
                buffer.write(f"Facture KZ NUTRITION\nDate: {last['date']}\nProduit: {last['produit']}\nQuantité: {last['quantite']}\nTotal: {last['total']} DZD\n")
                st.download_button("⬇️ Télécharger dernière facture (TXT)", data=buffer.getvalue(), file_name=f"facture_{last['id']}.txt")
            else:
                st.info("Aucune vente enregistrée.")

# -----------------------------
# GESTION CLIENTS
# -----------------------------
elif menu == "👥 Clients":
    st.title("👥 Gestion des Clients")

    with st.form("ajout_client", clear_on_submit=True):
        st.subheader("➕ Ajouter un client")
        nom = st.text_input("Nom du client")
        tel = st.text_input("Téléphone")
        email = st.text_input("Email")
        ctype = st.selectbox("Type", ["Sportif", "Revendeur", "Grossiste", "Autre"]) 
        submit = st.form_submit_button("Ajouter")
        if submit:
            if not nom:
                st.error("Le nom est requis.")
            else:
                cid = st.session_state.next_ids['client']
                st.session_state.next_ids['client'] += 1
                st.session_state.clients.append({
                    'id': cid,
                    'nom': nom,
                    'tel': tel,
                    'email': email,
                    'type': ctype
                })
                st.success(f"Client {nom} ajouté ✅")

    st.markdown("---")
    st.subheader("📋 Liste des clients")
    if st.session_state.clients:
        dfc = pd.DataFrame(st.session_state.clients)
        st.dataframe(dfc)
        # Modifier / supprimer simple via selection
        selc = st.selectbox("Sélectionner client pour modifier/supprimer", [f"{c['id']} - {c['nom']}" for c in st.session_state.clients])
        cid = int(selc.split(' - ')[0])
        client = get_client_by_id(cid)
        if client:
            c1, c2 = st.columns(2)
            with c1:
                if st.button("🖊️ Modifier client"):
                    st.session_state['edit_client'] = cid
            with c2:
                if st.button("❌ Supprimer client"):
                    st.session_state.clients = [c for c in st.session_state.clients if c['id'] != cid]
                    st.success("Client supprimé ✅")
                    st.rerun()

        if 'edit_client' in st.session_state and st.session_state['edit_client'] == cid:
            with st.form("form_edit_client"):
                nom2 = st.text_input("Nom", value=client['nom'])
                tel2 = st.text_input("Téléphone", value=client['tel'])
                email2 = st.text_input("Email", value=client['email'])
                type2 = st.selectbox("Type", ["Sportif","Revendeur","Grossiste","Autre"], index=0)
                save = st.form_submit_button("Enregistrer")
                if save:
                    client['nom'] = nom2
                    client['tel'] = tel2
                    client['email'] = email2
                    client['type'] = type2
                    st.success("Client modifié ✅")
                    st.session_state.pop('edit_client', None)
                    st.rerun()
    else:
        st.info("Aucun client enregistré.")

# -----------------------------
# RAPPORTS & STATS
# -----------------------------
elif menu == "📊 Rapports":
    st.title("📊 Rapports & Statistiques")
    if not st.session_state.ventes:
        st.info("Aucune donnée de ventes pour générer des rapports.")
    else:
        dfv = pd.DataFrame(st.session_state.ventes)
        dfv['date'] = pd.to_datetime(dfv['date'])
        st.subheader("📈 CA par produit")
        fig1 = px.bar(dfv.groupby('produit', as_index=False)['total'].sum(), x='produit', y='total', title='CA par produit')
        st.plotly_chart(fig1, use_container_width=True)

        st.subheader("📊 Ventes au fil du temps")
        df_time = dfv.set_index('date').resample('D').sum().fillna(0).reset_index()
        fig2 = px.line(df_time, x='date', y='total', title='CA quotidien')
        st.plotly_chart(fig2, use_container_width=True)

        st.subheader("🏆 Top produits")
        top = dfv.groupby('produit', as_index=False)['quantite'].sum().sort_values('quantite', ascending=False).head(10)
        st.table(top)

# -----------------------------
# EXPORT / IMPORT
# -----------------------------
elif menu == "⚙️ Export / Import":
    st.title("⚙️ Export / Import")

    st.subheader("Export")
    if st.session_state.produits:
        dfp = pd.DataFrame(st.session_state.produits)
        st.download_button("⬇️ Exporter produits (CSV)", data=df_to_csv_bytes(dfp), file_name='produits_kznutrition.csv', mime='text/csv')
    else:
        st.info("Aucun produit à exporter")

    if st.session_state.ventes:
        dfv = pd.DataFrame(st.session_state.ventes)
        st.download_button("⬇️ Exporter ventes (CSV)", data=df_to_csv_bytes(dfv), file_name='ventes_kznutrition.csv', mime='text/csv')
    else:
        st.info("Aucune vente à exporter")

    st.markdown('---')
    st.subheader("Import produits (CSV)")
    uploaded = st.file_uploader("Choisir un fichier CSV contenant: nom,categorie,prix,stock,description (image non importée)", type=['csv'])
    if uploaded:
        try:
            dfup = pd.read_csv(uploaded)
            required = {'nom','categorie','prix','stock'}
            if not required.issubset(set(dfup.columns)):
                st.error(f"Le CSV doit contenir au minimum les colonnes: {required}")
            else:
                for _, row in dfup.iterrows():
                    pid = st.session_state.next_ids['produit']
                    st.session_state.next_ids['produit'] += 1
                    st.session_state.produits.append({
                        'id': pid,
                        'nom': row['nom'],
                        'categorie': row.get('categorie','Autre'),
                        'prix': float(row['prix']),
                        'stock': int(row['stock']),
                        'description': row.get('description',''),
                        'image': None
                    })
                st.success('Import terminé ✅')
        except Exception as e:
            st.error(f"Erreur à l'import: {e}")

    st.markdown('\n---\n')
    st.write("Pense à sauvegarder/exporter régulièrement tes données.")

# FIN DU FICHIER
