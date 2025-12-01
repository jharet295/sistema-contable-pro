import streamlit as st
import pandas as pd
import sqlite3
import time
import hashlib
import io
import plotly.express as px
from PIL import Image, ImageDraw

# CONFIGURACIÓN DE PÁGINA
st.set_page_config(page_title="Sistema Contable PCGE Pro - Edición Navideña 🎅", page_icon="🎄", layout="wide")

# ESTILOS NAVIDEÑOS PRO (CSS)
st.markdown("""
    <style>
    :root {
        --xmas-red: #c00000;
        --xmas-green: #006400;
        --xmas-gold: #d4af37;
    }
    .stApp { background: linear-gradient(135deg, #f9f7f3 0%, #fdfcfa 100%); }
    
    /* ESTILOS DE TABLAS Y RESULTADOS (RESTAURADOS) */
    .er-row { display: flex; justify-content: space-between; padding: 8px; border-bottom: 1px solid #eee; }
    .er-total { background-color: #ffffcc; font-weight: 800; border-top: 2px solid #333; color: #000; }
    .er-subtotal { background-color: #f9f9f9; font-weight: 700; }
    .er-tributo { color: #d9534f; }
    .er-utilidad { background-color: #d4edda; color: #155724; font-weight: 800; border: 1px solid #c3e6cb; }

    /* TARJETAS KPI */
    .kpi-card {
        background: white; border-radius: 12px; padding: 1.2rem;
        box-shadow: 0 4px 12px rgba(0,0,0,0.1); border-top: 4px solid var(--xmas-red);
        text-align: center; margin-bottom: 10px;
    }
    .kpi-value { font-size: 1.6rem; font-weight: 800; color: var(--xmas-red); }
    .kpi-title { font-size: 0.85rem; color: #666; font-weight: 600; text-transform: uppercase; }
    
    /* COPOS DE NIEVE */
    @keyframes snowfall { 0% { transform: translateY(-10px); opacity: 0; } 100% { transform: translateY(100vh); opacity: 0.3; } }
    .snowflake { position: fixed; top: -20px; color: #ccc; font-size: 1.2rem; animation: snowfall 15s linear infinite; pointer-events: none; }
    </style>
    <div class="snowflake" style="left: 10%; animation-delay: 0s;">❄</div>
    <div class="snowflake" style="left: 50%; animation-delay: 4s;">❆</div>
    <div class="snowflake" style="left: 90%; animation-delay: 2s;">❄</div>
""", unsafe_allow_html=True)

# --- 1. DICCIONARIO PCGE ---
MAPA_PCGE = {
    'Caja y Bancos': '10', 'Valores Negociables': '11', 'Cuentas por Cobrar Comerciales': '12',
    'Cuentas por Cobrar a Vinculadas': '13', 'Otras Cuentas por Cobrar': '16', 'Existencias': '20',
    'Gastos Pagados por Anticipado': '18', 'Cuentas por Cobrar a Largo Plazo': '12.LP',
    'Cuentas por Cobrar a Vinculadas a LP': '13.LP', 'Otras Cuentas por Cobrar a LP': '16.LP',
    'Inversiones Permanentes': '30', 'Inmuebles, Maquinaria y Equipo (neto)': '33',
    'Activos Intangibles (neto)': '34', 'Impuesto a la Renta Diferido Activo': '37', 'Otros Activos': '38',
    'Tributos por Pagar': '40', 'Remuneraciones por Pagar': '41', 
    'Sobregiros y Pagarés Bancarios': '45', 'Cuentas por Pagar Comerciales': '42',
    'Cuentas por Pagar a Vinculadas': '43', 'Otras Cuentas por Pagar': '46',
    'Parte Corriente de Deudas a LP': '45.C', 'Deudas a Largo Plazo': '45.LP',
    'Cuentas por Pagar a Vinculadas LP': '43.LP', 'Ingresos Diferidos': '49',
    'Impuesto a la Renta Diferido Pasivo': '49.2', 'Capital': '50', 'Capital Adicional': '52',
    'Acciones de Inversión': '51', 'Excedentes de Revaluación': '57', 'Reservas Legales': '58',
    'Otras Reservas': '58.9', 'Resultados Acumulados': '59', 'Ventas Netas': '70',
    'Otros Ingresos Adicionales': '75', 'Costo de Ventas': '69', 'Gastos de Administración': '94',
    'Gastos de Venta': '95', 'Otros Ingresos': '76', 'Otros Gastos': '66',
    'Gastos Financieros': '67', 'Ingresos Financieros': '77'
}

# --- 2. BASE DE DATOS Y SEGURIDAD ---
def init_db():
    conn = sqlite3.connect('contabilidad.db')
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS usuarios (username TEXT PRIMARY KEY, password TEXT, profile_pic BLOB)')
    c.execute('''
        CREATE TABLE IF NOT EXISTS movimientos (
            id INTEGER PRIMARY KEY AUTOINCREMENT, usuario_id TEXT, fecha TEXT,
            descripcion TEXT, tipo_cuenta TEXT, rubro TEXT, monto REAL
        )
    ''')
    conn.commit(); conn.close()

init_db()

def hash_password(p): return hashlib.sha256(str.encode(p)).hexdigest()

def crear_usuario(u, p, profile_pic=None):
    conn = None
    try:
        conn = sqlite3.connect('contabilidad.db')
        pic_data = profile_pic if profile_pic else None
        if not pic_data:
            img = Image.new('RGB', (100, 100), color=(192, 0, 0))
            d = ImageDraw.Draw(img); d.text((35,35), "🎅", fill=(255,255,255))
            buf = io.BytesIO(); img.save(buf, format="PNG"); pic_data = buf.getvalue()
        conn.execute('INSERT INTO usuarios VALUES (?,?,?)', (u, hash_password(p), pic_data))
        conn.commit(); return True
    except: return False
    finally: 
        if conn: conn.close()

def obtener_foto(u):
    conn = sqlite3.connect('contabilidad.db'); c = conn.cursor()
    res = c.execute('SELECT profile_pic FROM usuarios WHERE username = ?', (u,)).fetchone()
    conn.close()
    return res[0] if res else None

def verificar_usuario(u, p):
    conn = sqlite3.connect('contabilidad.db')
    data = conn.execute('SELECT password FROM usuarios WHERE username = ?', (u,)).fetchone()
    conn.close()
    return data and data[0] == hash_password(p)

def obtener_datos(usuario):
    conn = sqlite3.connect('contabilidad.db')
    df = pd.read_sql_query("SELECT * FROM movimientos WHERE usuario_id = ?", conn, params=(usuario,))
    conn.close()
    return df

# --- 3. LÓGICA DE NEGOCIO ---
ESQUELETO_ACTIVO_CTE = ['Caja y Bancos', 'Valores Negociables', 'Cuentas por Cobrar Comerciales', 'Cuentas por Cobrar a Vinculadas', 'Otras Cuentas por Cobrar', 'Existencias', 'Gastos Pagados por Anticipado']
ESQUELETO_ACTIVO_NO_CTE = ['Cuentas por Cobrar a Largo Plazo', 'Cuentas por Cobrar a Vinculadas a LP', 'Otras Cuentas por Cobrar a LP', 'Inversiones Permanentes', 'Inmuebles, Maquinaria y Equipo (neto)', 'Activos Intangibles (neto)', 'Impuesto a la Renta Diferido Activo', 'Otros Activos']
ESQUELETO_PASIVO_CTE = ['Sobregiros y Pagarés Bancarios', 'Cuentas por Pagar Comerciales', 'Cuentas por Pagar a Vinculadas', 'Otras Cuentas por Pagar', 'Parte Corriente de Deudas a LP']
ESQUELETO_PASIVO_NO_CTE = ['Deudas a Largo Plazo', 'Cuentas por Pagar a Vinculadas LP', 'Ingresos Diferidos', 'Impuesto a la Renta Diferido Pasivo']
ESQUELETO_PATRIMONIO = ['Capital', 'Capital Adicional', 'Acciones de Inversión', 'Excedentes de Revaluación', 'Reservas Legales', 'Otras Reservas', 'Resultados Acumulados']

def generar_seccion_fija(df_movimientos, rubro_filtro, lista_esqueleto):
    df_esqueleto = pd.DataFrame({'descripcion': lista_esqueleto})
    df_real = df_movimientos[df_movimientos['rubro'] == rubro_filtro]
    if df_real.empty: df_agrupado = pd.DataFrame(columns=['descripcion', 'monto'])
    else: df_agrupado = df_real.groupby('descripcion')['monto'].sum().reset_index()
    df_final = pd.merge(df_esqueleto, df_agrupado, on='descripcion', how='left').fillna(0)
    df_final['Cod.'] = df_final['descripcion'].map(MAPA_PCGE).fillna('')
    df_final = df_final[['Cod.', 'descripcion', 'monto']]
    df_final.columns = ['Cod.', 'Cuenta Contable', 'Monto']
    return df_final

def generar_estado_resultados(df, porcentaje_participacion):
    ventas = df[df['rubro'] == 'Ventas Netas']['monto'].sum()
    otros_ing_add = df[df['rubro'] == 'Otros Ingresos Adicionales']['monto'].sum()
    costo_ventas = df[df['rubro'] == 'Costo de Ventas']['monto'].sum()
    g_admin = df[df['rubro'] == 'Gastos de Administración']['monto'].sum()
    g_venta = df[df['rubro'] == 'Gastos de Venta']['monto'].sum()
    otros_ing = df[df['rubro'] == 'Otros Ingresos']['monto'].sum()
    otros_gast = df[df['rubro'] == 'Otros Gastos']['monto'].sum()
    gast_fin = df[df['rubro'] == 'Gastos Financieros']['monto'].sum()
    ing_fin = df[df['rubro'] == 'Ingresos Financieros']['monto'].sum()
    
    total_ingresos = ventas + otros_ing_add
    utilidad_bruta = total_ingresos - costo_ventas
    utilidad_operativa = utilidad_bruta - g_admin - g_venta
    res_antes_partic = utilidad_operativa + otros_ing - otros_gast - gast_fin + ing_fin
    
    participacion = 0
    if res_antes_partic > 0: participacion = res_antes_partic * (porcentaje_participacion / 100)
    base_imponible = res_antes_partic - participacion
    impuesto = 0
    if base_imponible > 0: impuesto = base_imponible * 0.295
    utilidad_neta = base_imponible - impuesto
    return locals()

def inyectar_pasivo(df_pasivo, codigo, nombre, monto):
    if monto > 0:
        if nombre in df_pasivo['Cuenta Contable'].values:
            df_pasivo.loc[df_pasivo['Cuenta Contable'] == nombre, 'Monto'] += monto
        else:
            nueva_fila = pd.DataFrame({'Cod.': [codigo], 'Cuenta Contable': [nombre], 'Monto': [monto]})
            df_pasivo = pd.concat([df_pasivo, nueva_fila], ignore_index=True)
    return df_pasivo

# --- 4. EXCEL GENERATOR ---
def convertir_df_excel(t_ac, t_anc, t_pc, t_pnc, t_pat, res_er, df_ecp):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        workbook = writer.book
        pd.DataFrame(['ESTADO DE SITUACIÓN FINANCIERA']).to_excel(writer, sheet_name='Balance', startrow=0, index=False, header=False)
        start_row = 2
        for titulo, tabla in [('ACTIVO CORRIENTE', t_ac), ('ACTIVO NO CORRIENTE', t_anc), ('PASIVO CORRIENTE', t_pc), ('PASIVO NO CORRIENTE', t_pnc), ('PATRIMONIO', t_pat)]:
            pd.DataFrame([titulo]).to_excel(writer, sheet_name='Balance', startrow=start_row, index=False, header=False)
            tabla.to_excel(writer, sheet_name='Balance', startrow=start_row+1, index=False)
            start_row += len(tabla) + 3
        
        items_er = [["Ventas Netas", res_er['ventas']], ["Costo Ventas", -res_er['costo_ventas']], ["UTILIDAD BRUTA", res_er['utilidad_bruta']], ["Gastos Admin", -res_er['g_admin']], ["Gastos Venta", -res_er['g_venta']], ["UTILIDAD OPERATIVA", res_er['utilidad_operativa']], ["RESULTADO ANTES IMP.", res_er['res_antes_partic']], ["Participación", -res_er['participacion']], ["Impuesto Renta", -res_er['impuesto']], ["UTILIDAD NETA", res_er['utilidad_neta']]]
        pd.DataFrame(items_er, columns=["Concepto", "Monto"]).to_excel(writer, sheet_name='Resultados', index=False)
        df_ecp.to_excel(writer, sheet_name='Cambios Patrimonio')
    return output.getvalue()

# --- 5. PANTALLA PRINCIPAL ---
def pantalla_login():
    st.title("🔐 Acceso Navideño")
    u = st.text_input("Usuario"); p = st.text_input("Clave", type="password")
    st.markdown("""<div style="text-align:center; margin-top:2rem; background: linear-gradient(135deg, #c00000 0%, #006400 100%); border-radius:20px; padding:2rem; color:white;"><h2 style="margin:0;">🎄 Edición Navideña 2025 🎅</h2></div>""", unsafe_allow_html=True)
    if st.button("Entrar", use_container_width=True): 
        if verificar_usuario(u, p): st.session_state['usuario'] = u; st.rerun()
    with st.expander("✨ Crear cuenta nueva"):
        u2 = st.text_input("Nuevo Usuario"); p2 = st.text_input("Nueva Contraseña", type="password")
        pic = st.file_uploader("Foto Perfil (Opcional)", type=["png","jpg"])
        if st.button("Registrar", use_container_width=True):
            pic_data = pic.read() if pic else None
            if crear_usuario(u2, p2, pic_data): st.success("¡Creado!"); time.sleep(1); st.rerun()

def pantalla_dashboard():
    st.markdown(f"""
    <div style="text-align: center; margin-bottom: 1.5rem; padding: 1rem; background: linear-gradient(135deg, #006400 0%, #004d00 100%); border-radius: 16px; color: white;">
        <h1 style="color: white; margin: 0;">🎄 Panel Gerencial: {st.session_state['usuario']}</h1>
    </div>
    """, unsafe_allow_html=True)
    
    with st.sidebar:
        pic = obtener_foto(st.session_state['usuario'])
        if pic: st.image(pic, width=100)
        
        # BOTÓN BORRAR (VISIBLE ARRIBA)
        if st.button("🗑️ Borrar Datos Anteriores", type="primary", use_container_width=True):
            conn = sqlite3.connect('contabilidad.db')
            conn.execute("DELETE FROM movimientos WHERE usuario_id = ?", (st.session_state['usuario'],))
            conn.commit(); conn.close()
            st.success("Datos borrados."); time.sleep(1); st.rerun()
            
        st.header("⚙️ Configuración")
        tipo_empresa = st.selectbox("Rubro", ["Comercio (8%)", "Industria (10%)", "Servicios (5%)"])
        porc_sel = 8 if "8" in tipo_empresa else (10 if "10" in tipo_empresa else 5)
        st.divider()
        c1, c2 = st.columns(2)
        tc_usd = c1.number_input("USD", 3.75); tc_eur = c2.number_input("EUR", 4.10)
        if st.button("Cerrar Sesión"): del st.session_state['usuario']; st.rerun()

    with st.expander("📥 Subir Excel (Limpieza Automática)", expanded=False):
        archivo = st.file_uploader("Sube aquí", type=['xlsx'])
        if archivo and st.button("Procesar Datos 🎄"):
            try:
                df_new = pd.read_excel(archivo).astype({'Fecha': str})
                if 'Moneda' not in df_new.columns: df_new['Moneda'] = 'PEN'
                conn = sqlite3.connect('contabilidad.db'); c = conn.cursor()
                c.execute("DELETE FROM movimientos WHERE usuario_id = ?", (st.session_state['usuario'],))
                for _, row in df_new.iterrows():
                    monto = row['Monto']
                    if str(row['Moneda']).strip().upper() == 'USD': monto *= tc_usd
                    elif str(row['Moneda']).strip().upper() == 'EUR': monto *= tc_eur
                    c.execute('INSERT INTO movimientos (usuario_id, fecha, descripcion, tipo_cuenta, rubro, monto) VALUES (?,?,?,?,?,?)', (st.session_state['usuario'], row['Fecha'], row['Descripcion'], row['Tipo'], row['Rubro'], monto))
                conn.commit(); conn.close()
                st.success("✅ ¡Datos procesados!"); time.sleep(1); st.rerun()
            except Exception as e: st.error(f"Error: {e}")

    df = obtener_datos(st.session_state['usuario'])
    if df.empty: st.info("Sube datos para comenzar."); return

    # --- CÁLCULOS ---
    res_er = generar_estado_resultados(df, porc_sel)
    t_ac = generar_seccion_fija(df, 'Activo Corriente', ESQUELETO_ACTIVO_CTE)
    t_anc = generar_seccion_fija(df, 'Activo No Corriente', ESQUELETO_ACTIVO_NO_CTE)
    t_pc = generar_seccion_fija(df, 'Pasivo Corriente', ESQUELETO_PASIVO_CTE)
    t_pnc = generar_seccion_fija(df, 'Pasivo No Corriente', ESQUELETO_PASIVO_NO_CTE)
    t_pc = inyectar_pasivo(t_pc, '40', 'Tributos por Pagar', res_er['impuesto'])
    t_pc = inyectar_pasivo(t_pc, '41', 'Remuneraciones por Pagar', res_er['participacion'])
    
    tot_ac = t_ac['Monto'].sum(); tot_anc = t_anc['Monto'].sum()
    tot_pc = t_pc['Monto'].sum(); tot_pnc = t_pnc['Monto'].sum()
    total_activo = tot_ac + tot_anc

    t_pat = generar_seccion_fija(df, 'Patrimonio', ESQUELETO_PATRIMONIO)
    idx = t_pat[t_pat['Cuenta Contable'] == 'Resultados Acumulados'].index
    if not idx.empty: t_pat.loc[idx, 'Monto'] += res_er['utilidad_neta']
    tot_pat = t_pat['Monto'].sum()
    total_pas_pat = tot_pc + tot_pnc + tot_pat

    cols_p = ['Capital', 'Capital Adicional', 'Acciones de Inversión', 'Excedentes de Revaluación', 'Reservas Legales', 'Otras Reservas', 'Resultados Acumulados']
    filas = ["Saldos Iniciales", "Cambios políticas", "Corrección errores", "Distribución utilidades", "Dividendos", "Nuevos aportes", "Capitalización", "Redención Acciones", "Utilidad Ejercicio", "Otros ajustes"]
    df_ecp = pd.DataFrame(0.0, index=filas, columns=cols_p)
    for c_col in cols_p:
        monto = df[(df['rubro'] == 'Patrimonio') & (df['descripcion'] == c_col)]['monto'].sum()
        df_ecp.at["Saldos Iniciales", c_col] = monto
    df_ecp.at["Utilidad Ejercicio", "Resultados Acumulados"] = res_er['utilidad_neta']
    df_ecp.loc["SALDOS FINALES AL 31 DIC"] = df_ecp.sum(axis=0)
    df_ecp["TOTAL"] = df_ecp.sum(axis=1)

    # KPIS
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(f'<div class="kpi-card"><div class="kpi-title">VENTAS</div><div class="kpi-value">S/ {res_er["ventas"]:,.0f}</div></div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="kpi-card"><div class="kpi-title">UTILIDAD</div><div class="kpi-value">S/ {res_er["utilidad_neta"]:,.0f}</div></div>', unsafe_allow_html=True)
    c3.markdown(f'<div class="kpi-card"><div class="kpi-title">ACTIVOS</div><div class="kpi-value">S/ {total_activo:,.0f}</div></div>', unsafe_allow_html=True)
    diff = total_activo - total_pas_pat
    icon = "✅" if abs(diff)<1 else "⚠️"
    c4.markdown(f'<div class="kpi-card"><div class="kpi-title">BALANCE</div><div class="kpi-value">{icon}</div></div>', unsafe_allow_html=True)

    with st.sidebar:
        excel_data = convertir_df_excel(t_ac, t_anc, t_pc, t_pnc, t_pat, res_er, df_ecp)
        st.download_button("🎁 Bajar Excel", excel_data, 'Reporte_Navidad.xlsx', use_container_width=True)

    tab1, tab2, tab3, tab4, tab5 = st.tabs(["🧾 Balance", "📈 Resultados", "🎁 Patrimonio", "🎅 Diagnóstico", "🎄 Visual"])

    with tab1:
        # VALIDACIÓN GRANDE Y CLARA (RESTAURADA)
        if abs(diff) < 1.0:
            st.success(f"✅ ¡BALANCE CUADRADO! (Diferencia: S/ {diff:.2f})")
        else:
            st.error(f"❌ DESCUADRE: S/ {diff:,.2f}")

        c1, c2 = st.columns(2)
        with c1: 
            st.markdown("### 💰 ACTIVO")
            st.markdown("**ACTIVO CORRIENTE**"); st.dataframe(t_ac, hide_index=True, use_container_width=True)
            st.markdown("**ACTIVO NO CORRIENTE**"); st.dataframe(t_anc, hide_index=True, use_container_width=True)
            st.info(f"**TOTAL ACTIVO: S/ {total_activo:,.2f}**")
        with c2: 
            st.markdown("### 🧾 PASIVO Y PATRIMONIO")
            st.markdown("**PASIVO CORRIENTE**"); st.dataframe(t_pc, hide_index=True, use_container_width=True)
            st.markdown("**PASIVO NO CORRIENTE**"); st.dataframe(t_pnc, hide_index=True, use_container_width=True)
            st.markdown("**PATRIMONIO**"); st.dataframe(t_pat, hide_index=True, use_container_width=True)
            st.success(f"**TOTAL PASIVO + PATRIMONIO: S/ {total_pas_pat:,.2f}**")

    with tab2:
        st.subheader("Estado de Resultados Detallado")
        def er_row(label, value, css_class="er-row"):
            st.markdown(f'<div class="{css_class}"><span>{label}</span><span>S/ {value:,.2f}</span></div>', unsafe_allow_html=True)
        
        er_row("VENTAS NETAS", res_er['ventas'])
        er_row("Otros Ingresos", res_er['otros_ing_add'])
        er_row("TOTAL INGRESOS BRUTOS", res_er['total_ingresos'], "er-row er-subtotal")
        er_row("(-) Costo de Ventas", -res_er['costo_ventas'])
        er_row("UTILIDAD BRUTA", res_er['utilidad_bruta'], "er-row er-total")
        st.write("")
        er_row("(-) Gastos Admin", -res_er['g_admin'])
        er_row("(-) Gastos Venta", -res_er['g_venta'])
        er_row("UTILIDAD OPERATIVA", res_er['utilidad_operativa'], "er-row er-total")
        st.write("")
        er_row("(+) Ingresos Financieros", res_er['ing_fin'])
        er_row("(-) Gastos Financieros", -res_er['gast_fin'])
        er_row("(+) Otros Ingresos", res_er['otros_ing'])
        er_row("(-) Otros Gastos", -res_er['otros_gast'])
        er_row("RES. ANTES IMPUESTOS", res_er['res_antes_partic'], "er-row er-subtotal")
        st.write("")
        er_row(f"(-) Participación ({porc_sel}%)", -res_er['participacion'], "er-row er-tributo")
        er_row("(-) Impuesto Renta (29.5%)", -res_er['impuesto'], "er-row er-tributo")
        er_row("UTILIDAD NETA DEL EJERCICIO", res_er['utilidad_neta'], "er-row er-utilidad")

    with tab3:
        st.subheader("Estado de Cambios en el Patrimonio")
        def highlight_total(s): return ['background-color: #ffffcc; font-weight: bold' if s.name == 'TOTAL' else '' for _ in s]
        def highlight_final(s): return ['background-color: #d4edda; font-weight: bold' if s.name == 'SALDOS FINALES AL 31 DIC' else '' for _ in s]
        st.dataframe(df_ecp.style.format("S/ {:,.2f}").apply(highlight_total, axis=0).apply(highlight_final, axis=1), use_container_width=True)

    with tab4:
        st.subheader("🎅 Diagnóstico Detallado")
        margen = (res_er['utilidad_neta']/res_er['ventas'])*100 if res_er['ventas'] > 0 else 0
        liquidez = tot_ac / tot_pc if tot_pc > 0 else 99
        
        with st.chat_message("assistant"):
            st.write("### 🎁 Regalo 1: Rentabilidad")
            if margen > 15: st.success(f"**¡Excelente!** De cada 100 soles que vendes, te quedas con **S/ {margen:.1f}** de ganancia.")
            elif margen > 0: st.warning(f"**Positivo.** Te quedan **S/ {margen:.1f}** por cada 100 vendidos. Cuida tus gastos.")
            else: st.error("🚨 **Alerta:** Estás perdiendo dinero.")
            
            st.write("### 🦌 Regalo 2: Liquidez")
            if liquidez >= 1.5: st.success(f"**Sólida.** Tienes **S/ {liquidez:.2f}** para pagar cada sol de deuda.")
            elif liquidez >= 1: st.warning("**Con las justas.** Tienes lo exacto para pagar.")
            else: st.error("🚨 **Peligro:** No tienes suficiente efectivo para pagar tus deudas hoy.")
            
            st.write("### 👷 Regalo 3: Trabajadores")
            if res_er['participacion'] > 0: st.info(f"Debes repartir **S/ {res_er['participacion']:,.2f}** en utilidades a tu equipo.")
            else: st.write("No hay utilidades para repartir este año.")

    with tab5:
        c1, c2 = st.columns(2)
        with c1:
            # GRÁFICO PASTEL COMPLETO
            d = pd.DataFrame({
                'Rubro': ['Costo Ventas', 'Gastos Admin', 'Gastos Venta', 'Gastos Fin.', 'Otros Gastos'],
                'Monto': [res_er['costo_ventas'], res_er['g_admin'], res_er['g_venta'], res_er['gast_fin'], res_er['otros_gast']]
            })
            d = d[d['Monto']>0]
            if not d.empty: st.plotly_chart(px.pie(d, values='Monto', names='Rubro', title='🎄 Distribución de Gastos', color_discrete_sequence=px.colors.sequential.RdBu), use_container_width=True)
        with c2:
            # GRÁFICO DE BARRAS POSITIVO (CORREGIDO)
            gastos_totales = abs(res_er['total_ingresos'] - res_er['utilidad_neta'])
            d2 = pd.DataFrame({'Concepto':['Ingresos','Egresos','Utilidad'], 'Monto':[res_er['total_ingresos'], gastos_totales, res_er['utilidad_neta']]})
            st.plotly_chart(px.bar(d2, x='Concepto', y='Monto', color='Concepto', title='🎁 Flujo Navideño', color_discrete_map={'Ingresos':'#006400', 'Egresos':'#c00000', 'Utilidad':'#d4af37'}), use_container_width=True)

if 'usuario' not in st.session_state:
    pantalla_login()
else:
    pantalla_dashboard()