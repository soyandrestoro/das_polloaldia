import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import os

st.set_page_config(
    page_title="Dashboard Energético - Pollo al Día",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
div[data-baseweb="select"] > div {
    background-color: #101525 !important;
    border: 1px solid rgba(140,155,176,0.25) !important;
}
div[data-baseweb="input"] > div {
    background-color: #101525 !important;
    border: 1px solid rgba(140,155,176,0.25) !important;
}
div[data-baseweb="popover"] { background-color: #101525 !important; }
</style>
""", unsafe_allow_html=True)

# ── Constantes ───────────────────────────────────────────────────────────────

MESES_COLS = ['enero 2026', 'febrero 2026', 'marzo 2026', 'abril 2026']
MESES_KEYS = ['2026-01', '2026-02', '2026-03', '2026-04']
MESES_TARIFA = {
    '2026-01': 'enero 1, 2026',
    '2026-02': 'febrero 1, 2026',
    '2026-03': 'marzo 1, 2026',
    '2026-04': 'abril 1, 2026',
}

TODOS = "Todos"

FUENTES = [
    {
        'consumo': 'Pollo_al_dia - CEDENAR.csv',
        'tarifas': 'Tarifas Pollo Al Dia - CEDENAR.csv',
        'col_tarifa': 'CEDENAR',
        'label': 'CEDENAR',
    },
    {
        'consumo': 'Pollo_al_dia - ASC INGENIERIA.csv',
        'tarifas': 'Tarifas Pollo Al Dia - ASC INGENIERIA.csv',
        'col_tarifa': 'ASC',
        'label': 'ASC INGENIERIA',
    },
    {
        'consumo': 'Pollo_al_dia - CEO Popayan.csv',
        'tarifas': 'Tarifas Pollo Al Dia - CEO POPAYAN.csv',
        'col_tarifa': 'CEO',
        'label': 'CEO POPAYAN',
    },
    {
        'consumo': 'Pollo_al_dia - Vatia Popayan.csv',
        'tarifas': 'Tarifas Pollo Al Dia - VATIA.csv',
        'col_tarifa': 'VATIA',
        'label': 'VATIA',
    },
]

ARCHIVOS_CSV = [f['consumo'] for f in FUENTES] + [f['tarifas'] for f in FUENTES]

COLORES_OP = {
    'CEDENAR':        '#FFB627',
    'ASC INGENIERIA': '#FF6B35',
    'CEO POPAYAN':    '#9B59B6',
    'VATIA':          '#E74C3C',
}
COLORES_BIA = {
    'CEDENAR':        '#2ECC71',
    'ASC INGENIERIA': '#09B4CC',
    'CEO POPAYAN':    '#7555F3',
    'VATIA':          '#1ABC9C',
}

# ── Helpers ──────────────────────────────────────────────────────────────────

def limpiar_num(v):
    if pd.isna(v):
        return 0.0
    if isinstance(v, str):
        return float(v.replace(',', '').strip())
    return float(v)

def limpiar_tarifa_nueva(v):
    # Tariff values use comma as decimal separator: "816,78" → 816.78
    if pd.isna(v):
        return 0.0
    if isinstance(v, str):
        return float(v.replace('$', '').strip().replace(',', '.'))
    return float(v)

def callout(texto, color='#2ECC71', icono=''):
    st.markdown(
        f"<div style='background:#101525;border-left:3px solid {color};"
        f"padding:10px 14px;border-radius:4px;margin:8px 0 16px 0;"
        f"font-size:0.84em;color:#8C9BB0;line-height:1.5'>"
        f"{('<b style=\"color:' + color + '\">' + icono + '</b> ') if icono else ''}{texto}</div>",
        unsafe_allow_html=True,
    )

# ── Carga de datos ────────────────────────────────────────────────────────────

def mtimes_csv():
    return tuple(os.path.getmtime(f) for f in ARCHIVOS_CSV if os.path.exists(f))

@st.cache_data
def cargar_datos(mtimes):
    registros = []

    for fuente in FUENTES:
        t = pd.read_csv(fuente['tarifas'], sep=',', encoding='utf-8-sig')
        t.columns = [c.strip() for c in t.columns]
        col_mes_t = t.columns[0]
        col_op    = fuente['col_tarifa']
        col_bia_t = next(c for c in t.columns if c.upper() == 'BIA')

        tarifas = {}
        for _, row in t.iterrows():
            mes_str = str(row[col_mes_t]).strip()
            tarifas[mes_str] = (
                limpiar_tarifa_nueva(row[col_op]),
                limpiar_tarifa_nueva(row[col_bia_t]),
            )

        df_c = pd.read_csv(fuente['consumo'], sep=',', encoding='utf-8-sig')
        cols = list(df_c.columns)
        col_dir  = cols[0]   # full address
        col_cc   = cols[1]   # account code (CC)
        col_tipo = cols[3]   # TIENDA O GRANJA (human-readable sede name)

        for _, row in df_c.iterrows():
            direccion       = str(row[col_dir]).strip()
            cuenta          = str(row[col_tipo]).strip()
            cc              = str(row[col_cc]).strip()
            comercializador = fuente['label']

            for mes_col, mes_key in zip(MESES_COLS, MESES_KEYS):
                if mes_col not in df_c.columns:
                    continue
                consumo = limpiar_num(row[mes_col])
                if consumo <= 0:
                    continue

                tarifa_key = MESES_TARIFA.get(mes_key)
                if tarifa_key not in tarifas:
                    continue

                tarifa_op, tarifa_bia = tarifas[tarifa_key]
                costo_op  = consumo * tarifa_op
                costo_bia = consumo * tarifa_bia
                ahorro    = costo_op - costo_bia

                registros.append({
                    'cuenta':          cuenta,
                    'cc':              cc,
                    'direccion':       direccion,
                    'comercializador': comercializador,
                    'mes':             mes_key,
                    'consumo':         consumo,
                    'tarifa_op':       tarifa_op,
                    'tarifa_bia':      tarifa_bia,
                    'costo_op':        costo_op,
                    'costo_bia':       costo_bia,
                    'ahorro_bruto':    ahorro,
                    'ahorro_neto':     ahorro,
                })

    return pd.DataFrame(registros)

df = cargar_datos(mtimes_csv())

# ── Encabezado ────────────────────────────────────────────────────────────────

st.title("⚡ Dashboard Energético")
st.markdown("**Pollo al Día** | CEDENAR / ASC / CEO / VATIA vs BIA | Ene – Abr 2026")
st.markdown("---")

# ── Búsqueda y filtros ────────────────────────────────────────────────────────

if 'ultimo_comercializador' not in st.session_state:
    st.session_state.ultimo_comercializador = TODOS

def reiniciar_filtros():
    st.session_state['busqueda_widget']        = ''
    st.session_state['comercializador_widget'] = TODOS
    st.session_state['sede_widget']            = TODOS
    st.session_state['mes_widget']             = TODOS
    st.session_state['heatmap_sedes_widget']   = []
    st.session_state['detalle_cuentas_widget'] = []
    st.session_state['ranking_sede_widget']    = TODOS
    st.session_state['ultimo_comercializador'] = TODOS

col_titulo, col_btn = st.columns([6, 1])
with col_titulo:
    st.markdown("### Filtros")
with col_btn:
    st.markdown("<div style='padding-top:28px'>", unsafe_allow_html=True)
    st.button("✕ Limpiar", on_click=reiniciar_filtros, use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)

busqueda = st.text_input("🔍 Buscar por sede o dirección",
                         placeholder="Ej: GRANJA EUCALIPTOS", key="busqueda_widget")

c1, c2, c3 = st.columns(3)

with c1:
    comercializadores_ord = sorted(df['comercializador'].unique().tolist())
    comercializador = st.selectbox(
        "Comercializador",
        [TODOS] + comercializadores_ord,
        index=0, key="comercializador_widget",
    )

if comercializador != st.session_state.ultimo_comercializador:
    st.session_state.ultimo_comercializador = comercializador
    if 'sede_widget' in st.session_state:
        del st.session_state['sede_widget']

pool = df if comercializador == TODOS else df[df['comercializador'] == comercializador]
sedes_disp = [TODOS] + sorted(pool['cuenta'].astype(str).unique().tolist())

with c2:
    sede = st.selectbox("Sede", sedes_disp, index=0, key="sede_widget")

with c3:
    mes = st.selectbox("Mes", [TODOS] + sorted(df['mes'].unique().tolist()),
                       index=0, key="mes_widget")

# Aplicar filtros
filtrado = df.copy()
if busqueda:
    mask = (filtrado['cuenta'].astype(str).str.contains(busqueda, case=False) |
            filtrado['direccion'].astype(str).str.contains(busqueda, case=False))
    filtrado = filtrado[mask]
if comercializador != TODOS:
    filtrado = filtrado[filtrado['comercializador'] == comercializador]
if sede != TODOS:
    filtrado = filtrado[filtrado['cuenta'].astype(str) == sede]
if mes != TODOS:
    filtrado = filtrado[filtrado['mes'] == mes]

# Banner de estado
st.markdown("---")
partes = []
if busqueda:                  partes.append(f"**Búsqueda:** {busqueda}")
if comercializador != TODOS:  partes.append(f"**Comercializador:** {comercializador}")
if sede != TODOS:             partes.append(f"**Sede:** {sede}")
if mes != TODOS:              partes.append(f"**Mes:** {mes}")
prefijo = "Filtros activos: " + " • ".join(partes) if partes else "Mostrando todos los datos"
st.info(f"{prefijo} • **{len(filtrado)} registros**")

# ── Tarjetas ──────────────────────────────────────────────────────────────────

total_consumo = filtrado['consumo'].sum()
total_op      = filtrado['costo_op'].sum()
total_bia     = filtrado['costo_bia'].sum()
ahorro_total  = total_op - total_bia

st.markdown("### Resumen")
c1, c2, c3, c4 = st.columns(4)

c1.metric("Consumo", f"{total_consumo:,.0f} kWh",
          help="Energía consumida en el período seleccionado")
c2.metric("Valor con Operador", f"${total_op:,.0f}",
          help="Costo total pagando tarifa del operador actual")
c3.metric("Valor con BIA", f"${total_bia:,.0f}",
          help="Costo total pagando tarifa BIA")

if ahorro_total > 0:
    delta_txt   = f"+${ahorro_total:,.0f} ahorrados"
    delta_color = "normal"
else:
    delta_txt   = "Sin ahorro en tarifa"
    delta_color = "off"

c4.metric("Ahorro vs Operador", f"${ahorro_total:,.0f}",
          delta=delta_txt, delta_color=delta_color,
          help="Diferencia Operador − BIA")

# ── Gráficos ──────────────────────────────────────────────────────────────────

if len(filtrado) > 0:
    st.markdown("---")
    st.markdown("### Visualizaciones")

    # ── Tarifas Operador vs BIA ────────────────────────────────────────────────

    st.markdown("### Comportamiento de Tarifas ($/kWh)")

    tarifas_mes = (
        filtrado
        .groupby(['mes', 'comercializador'], as_index=False)
        .agg(tarifa_op=('tarifa_op', 'first'), tarifa_bia=('tarifa_bia', 'first'))
        .sort_values(['comercializador', 'mes'])
    )

    fig_tarifas = go.Figure()
    for com in sorted(tarifas_mes['comercializador'].unique()):
        sub   = tarifas_mes[tarifas_mes['comercializador'] == com]
        c_op  = COLORES_OP.get(com, '#FFB627')
        c_bia = COLORES_BIA.get(com, '#09B4CC')
        fig_tarifas.add_trace(go.Scatter(
            x=sub['mes'], y=sub['tarifa_op'],
            mode='lines+markers', name=f'{com} (Operador)',
            line=dict(color=c_op, width=1.5, shape='spline'),
            marker=dict(size=5, symbol='circle', color=c_op, line=dict(width=0)),
            hovertemplate='$%{y:.4f}/kWh<extra>' + com + ' · Operador</extra>',
        ))
        fig_tarifas.add_trace(go.Scatter(
            x=sub['mes'], y=sub['tarifa_bia'],
            mode='lines+markers', name=f'BIA · {com}',
            line=dict(color=c_bia, width=1.5, dash='dot', shape='spline'),
            marker=dict(size=5, symbol='diamond', color=c_bia, line=dict(width=0)),
            hovertemplate='$%{y:.4f}/kWh<extra>BIA · ' + com + '</extra>',
        ))

    fig_tarifas.update_layout(
        hovermode='x unified', template='plotly_dark', height=360,
        plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
        legend=dict(orientation='h', yanchor='bottom', y=1.05, xanchor='left', x=0,
                    font=dict(size=11), bgcolor='rgba(0,0,0,0)', borderwidth=0),
        xaxis=dict(title='', tickfont=dict(size=11),
                   showgrid=True, gridcolor='rgba(140,155,176,0.12)', zeroline=False, showline=False),
        yaxis=dict(title='$/kWh', tickfont=dict(size=11), tickformat='$.3f',
                   showgrid=True, gridcolor='rgba(140,155,176,0.12)', zeroline=False, showline=False),
        margin=dict(t=10, b=40, l=60, r=20),
        hoverlabel=dict(bgcolor='#101525', bordercolor='#1A2035', font=dict(size=12)),
    )
    st.plotly_chart(fig_tarifas, use_container_width=True)

    spreads_mes = (
        filtrado.groupby('mes', as_index=False)
        .agg(costo_op=('costo_op', 'sum'), costo_bia=('costo_bia', 'sum'), consumo=('consumo', 'sum'))
        .assign(spread=lambda x: (x['costo_op'] - x['costo_bia']) / x['consumo'])
    )
    mejor = spreads_mes.nlargest(1, 'spread').iloc[0]
    meses_bia_gana = (spreads_mes['spread'] > 0).sum()
    meses_total = len(spreads_mes)
    if mejor['spread'] > 0:
        callout(
            f"BIA fue más barata que el operador en <b style='color:#FFFFFF'>{meses_bia_gana} de {meses_total} meses</b>. "
            f"Mayor ventaja en <b style='color:#FFFFFF'>{mejor['mes']}</b>: "
            f"<b style='color:#2ECC71'>${mejor['spread']:,.2f}/kWh</b> por debajo del operador.",
            color='#2ECC71'
        )
    else:
        callout(
            "En el período seleccionado el operador estuvo por debajo de BIA en tarifa pura.",
            color='#FFB627'
        )

    por_mes = (
        filtrado
        .groupby('mes', as_index=False)
        .agg(
            ahorro_bruto=('ahorro_bruto', 'sum'),
            ahorro_neto=('ahorro_neto', 'sum'),
            costo_op=('costo_op', 'sum'),
            costo_bia=('costo_bia', 'sum'),
            consumo=('consumo', 'sum'),
        )
        .sort_values('mes')
    )

    # ── Waterfall mensual ─────────────────────────────────────────────────────

    meses_wf   = list(por_mes['mes']) + ['Total']
    valores_wf = list(por_mes['ahorro_neto'])
    medidas_wf = ['relative'] * len(por_mes) + ['total']
    textos_wf  = [f"${v:,.0f}" for v in por_mes['ahorro_neto']] + [f"${sum(por_mes['ahorro_neto']):,.0f}"]

    fig_wf = go.Figure(go.Waterfall(
        orientation='v', measure=medidas_wf,
        x=meses_wf, y=valores_wf + [0],
        text=textos_wf, textposition='outside', textfont=dict(size=11),
        connector=dict(line=dict(color='#8C9BB0', width=1)),
        increasing=dict(marker=dict(color='#2ECC71')),
        decreasing=dict(marker=dict(color='#8C9BB0')),
        totals=dict(marker=dict(color='#7555F3')),
    ))
    fig_wf.update_layout(
        title='Flujo de Ahorro Mensual (Operador vs BIA)',
        xaxis_title='Mes', yaxis_title='Monto ($)',
        template='plotly_dark', height=420, showlegend=False,
    )
    st.plotly_chart(fig_wf, use_container_width=True)

    total_neto = por_mes['ahorro_neto'].sum()
    mejor_mes_wf = por_mes.nlargest(1, 'ahorro_neto').iloc[0]
    if total_neto > 0:
        callout(
            f"Ahorro acumulado: <b style='color:#2ECC71'>${total_neto:,.0f}</b> — "
            f"BIA es más económica en el período. Mejor mes: <b style='color:#FFFFFF'>{mejor_mes_wf['mes']}</b> "
            f"con <b style='color:#2ECC71'>${mejor_mes_wf['ahorro_neto']:,.0f}</b>.",
            color='#2ECC71'
        )
    else:
        callout(
            f"En este período la tarifa BIA superó al operador en <b style='color:#FFFFFF'>${abs(total_neto):,.0f}</b>.",
            color='#FFB627'
        )

    # ── Heatmap + Participación de Sede ──────────────────────────────────────

    por_sede = (
        filtrado
        .groupby('cuenta', as_index=False)
        .agg(
            consumo        =('consumo',        'sum'),
            ahorro_neto    =('ahorro_neto',    'sum'),
            comercializador=('comercializador', 'first'),
        )
    )

    c1, c2 = st.columns(2)

    with c1:
        st.markdown("**Mapa de Calor — Ahorro Neto por Sede y Mes**")
        st.caption(
            "Muestra el ahorro de cada sede en cada mes. "
            "Verde = BIA genera ahorro · Morado = Operador es más económico ese mes. "
            "Selecciona las sedes que quieres comparar."
        )
        cuentas_disp_hm = sorted(filtrado['cuenta'].astype(str).unique().tolist())
        sedes_hm = st.multiselect(
            "Sedes a visualizar",
            options=cuentas_disp_hm,
            default=[],
            placeholder="Selecciona una o varias sedes…",
            key="heatmap_sedes_widget",
        )

        if not sedes_hm:
            st.info("Selecciona al menos una sede para ver el mapa de calor.")
        else:
            df_hm = filtrado[filtrado['cuenta'].astype(str).isin(sedes_hm)]
            pivot = df_hm.pivot_table(
                index='cuenta', columns='mes', values='ahorro_neto',
                aggfunc='sum', fill_value=0,
            )
            cols_ord = [m for m in MESES_KEYS if m in pivot.columns]
            pivot = pivot[cols_ord]
            pivot = pivot.loc[pivot.sum(axis=1).sort_values(ascending=True).index]

            fig_hm = go.Figure(go.Heatmap(
                z=pivot.values,
                x=list(pivot.columns),
                y=[str(c) for c in pivot.index],
                colorscale=[[0.0, '#7555F3'], [0.5, '#101525'], [1.0, '#2ECC71']],
                zmid=0, hoverongaps=False,
                hovertemplate='<b>%{y}</b><br>Mes: %{x}<br>Ahorro neto: $%{z:,.0f}<extra></extra>',
                colorbar=dict(title='Ahorro ($)', tickformat='$,.0f'),
            ))
            fig_hm.update_layout(
                title='', xaxis_title='Mes', yaxis_title='',
                template='plotly_dark',
                height=max(300, len(pivot) * 40 + 100),
            )
            st.plotly_chart(fig_hm, use_container_width=True)

            sede_top = df_hm.groupby('cuenta')['ahorro_neto'].sum().idxmax()
            val_top  = df_hm.groupby('cuenta')['ahorro_neto'].sum().max()
            if val_top > 0:
                callout(
                    f"De las sedes seleccionadas, <b style='color:#FFFFFF'>{sede_top}</b> es la que más aporta "
                    f"con <b style='color:#2ECC71'>${val_top:,.0f}</b> de ahorro neto acumulado.",
                    color='#2ECC71'
                )
            else:
                callout(
                    "Ninguna de las sedes seleccionadas tiene ahorro positivo en el período.",
                    color='#FFB627'
                )

    with c2:
        st.markdown("**Participación de Sede**")
        st.markdown("""
<div style='background:#101525;border-left:3px solid #7555F3;padding:10px 14px;
            border-radius:4px;margin:4px 0 12px 0;font-size:0.82em;color:#8C9BB0;line-height:1.6'>
<b style='color:#FFFFFF'>¿Sobre qué se calcula?</b><br>
Cada barra muestra el <b style='color:#FFFFFF'>peso porcentual</b> de la sede seleccionada
dentro del <b style='color:#FFFFFF'>total que muestran los filtros activos</b> — no sobre el universo completo.<br><br>
⚡ <b style='color:#09B4CC'>Consumo</b> — fracción de la energía total del período.<br>
💰 <b style='color:#2ECC71'>Ahorro</b> — porción del ahorro (o diferencia) que aporta esta sede.<br>
🟡 <b style='color:#FFB627'>Costo Operador</b> — peso de esta sede en el costo total con el operador actual.<br>
🟣 <b style='color:#7555F3'>Costo BIA</b> — peso en el costo real con BIA.<br><br>
<span style='color:rgba(140,155,176,0.6)'>Las barras llegan al 100% del total filtrado.</span>
</div>
""", unsafe_allow_html=True)

        ranking  = por_sede.sort_values('ahorro_neto', ascending=False)
        sede_opts = [TODOS] + ranking['cuenta'].astype(str).tolist()
        sede_sel  = st.selectbox(
            "Selecciona una sede",
            sede_opts, index=0,
            key="ranking_sede_widget",
        )

        if sede_sel == TODOS:
            st.info("Selecciona una sede para ver su participación en el resultado global.")
        else:
            det = filtrado[filtrado['cuenta'].astype(str) == sede_sel]
            com_sede   = det['comercializador'].iloc[0] if len(det) else '—'
            s_consumo  = det['consumo'].sum()
            s_ahorro   = det['ahorro_neto'].sum()
            s_op       = det['costo_op'].sum()
            s_bia      = det['costo_bia'].sum()
            g_consumo  = filtrado['consumo'].sum()
            g_ahorro   = filtrado['ahorro_neto'].sum()
            g_op       = filtrado['costo_op'].sum()
            g_bia      = filtrado['costo_bia'].sum()

            def _pct(a, b): return round(a / b * 100, 1) if b else 0.0

            p_consumo = _pct(s_consumo, g_consumo)
            p_ahorro  = _pct(s_ahorro,  g_ahorro)
            p_op      = _pct(s_op,      g_op)
            p_bia     = _pct(s_bia,     g_bia)

            c_ahorro = '#2ECC71' if s_ahorro > 0 else '#8C9BB0'
            st.markdown(
                f"<span style='color:#8C9BB0;font-size:0.82em'>{com_sede}</span>&nbsp;&nbsp;"
                f"<span style='color:{c_ahorro};font-weight:600'>Ahorro: ${s_ahorro:,.0f}</span>",
                unsafe_allow_html=True,
            )

            ma, mb = st.columns(2)
            ma.metric("⚡ Consumo",        f"{p_consumo:.1f}%", f"{s_consumo:,.0f} kWh", delta_color="off")
            mb.metric("💰 Ahorro",         f"{p_ahorro:.1f}%",  f"${s_ahorro:,.0f}",     delta_color="off")
            mc, md = st.columns(2)
            mc.metric("🟡 Costo Operador", f"{p_op:.1f}%",      f"${s_op:,.0f}",         delta_color="off")
            md.metric("🟣 Costo BIA",      f"{p_bia:.1f}%",     f"${s_bia:,.0f}",        delta_color="off")

            st.markdown("")

            labels = ['Consumo', 'Ahorro', 'Costo Operador', 'Costo BIA']
            vals   = [p_consumo, p_ahorro, p_op, p_bia]
            colors = ['#09B4CC', c_ahorro, '#FFB627', '#7555F3']

            fig_p = go.Figure()
            fig_p.add_trace(go.Bar(
                x=[100] * 4, y=labels, orientation='h',
                marker_color='rgba(140,155,176,0.1)',
                showlegend=False, hoverinfo='skip',
            ))
            fig_p.add_trace(go.Bar(
                x=vals, y=labels, orientation='h',
                marker_color=colors,
                text=[f"{v:.1f}%" for v in vals],
                textposition='inside', textfont=dict(size=12, color='#FFFFFF'),
                showlegend=False,
                hovertemplate='%{y}: %{x:.1f}% del total<extra></extra>',
            ))
            fig_p.update_layout(
                barmode='overlay', template='plotly_dark', height=240,
                plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                xaxis=dict(range=[0, 100], showgrid=False, showticklabels=False, zeroline=False),
                yaxis=dict(showgrid=False, tickfont=dict(size=11)),
                margin=dict(t=0, b=10, l=120, r=20),
            )
            st.plotly_chart(fig_p, use_container_width=True)

            if s_ahorro > 0:
                callout(
                    f"Esta sede aporta el <b style='color:#2ECC71'>{p_ahorro:.1f}%</b> del ahorro total "
                    f"con solo el <b style='color:#FFFFFF'>{p_consumo:.1f}%</b> del consumo — "
                    f"<b style='color:#2ECC71'>ratio favorable para BIA</b>.",
                    color='#2ECC71'
                )
            else:
                callout(
                    f"Esta sede consume el <b style='color:#FFFFFF'>{p_consumo:.1f}%</b> de la energía total "
                    f"pero su ahorro es negativo en el período.",
                    color='#FFB627'
                )

    # ── Costo Comparativo + Acumulado ─────────────────────────────────────────

    c1, c2 = st.columns(2)

    with c1:
        fig = go.Figure([
            go.Bar(
                x=por_mes['mes'], y=por_mes['costo_op'],
                name='Operador', marker_color='#7555F3',
                text=[f"${v:,.0f}" for v in por_mes['costo_op']],
                textposition='outside', textfont=dict(size=10, color='#8C9BB0'),
                hovertemplate='Operador %{x}: $%{y:,.0f}<extra></extra>',
            ),
            go.Bar(
                x=por_mes['mes'], y=por_mes['costo_bia'],
                name='BIA', marker_color='#09B4CC',
                text=[f"${v:,.0f}" for v in por_mes['costo_bia']],
                textposition='outside', textfont=dict(size=10, color='#8C9BB0'),
                hovertemplate='BIA %{x}: $%{y:,.0f}<extra></extra>',
            ),
        ])
        fig.update_layout(
            title="Costo Comparativo (Operador vs BIA)",
            xaxis_title="", yaxis_title="$",
            barmode='group', hovermode='x unified',
            template='plotly_dark', height=420,
            plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
            legend=dict(orientation='h', yanchor='top', y=-0.15, xanchor='center', x=0.5,
                        bgcolor='rgba(0,0,0,0)', borderwidth=0),
            yaxis=dict(showgrid=True, gridcolor='rgba(140,155,176,0.12)', zeroline=False),
            xaxis=dict(showgrid=False),
            margin=dict(t=40, b=60, l=60, r=20),
            uniformtext=dict(mode='hide', minsize=9),
        )
        st.plotly_chart(fig, use_container_width=True)

        total_ahorro_bruto = por_mes['ahorro_bruto'].sum()
        if total_ahorro_bruto > 0:
            callout(
                f"BIA fue <b style='color:#2ECC71'>${total_ahorro_bruto:,.0f}</b> "
                f"más económica que el operador en el período.",
                color='#2ECC71'
            )
        else:
            callout(
                f"En este período la tarifa BIA superó al operador en <b style='color:#FFFFFF'>${abs(total_ahorro_bruto):,.0f}</b>.",
                color='#FFB627'
            )

    with c2:
        por_mes['acumulado'] = por_mes['ahorro_neto'].cumsum()
        fig = go.Figure([
            go.Scatter(
                x=por_mes['mes'], y=por_mes['acumulado'],
                mode='lines+markers', name='Acumulado Neto',
                line=dict(color='#09B4CC', width=3), fill='tozeroy'
            )
        ])
        fig.update_layout(
            title="Acumulado Neto por Período",
            xaxis_title="Mes", yaxis_title="Monto Acumulado ($)",
            hovermode='x', template='plotly_dark', height=400,
        )
        st.plotly_chart(fig, use_container_width=True)

        ultimo_acum = por_mes['acumulado'].iloc[-1]
        tendencia   = por_mes['ahorro_neto'].iloc[-1] - por_mes['ahorro_neto'].iloc[0]
        if ultimo_acum > 0:
            callout(
                f"La curva cierra en <b style='color:#2ECC71'>${ultimo_acum:,.0f}</b> positivo — "
                f"BIA es más económica en el horizonte analizado.",
                color='#2ECC71'
            )
        else:
            if tendencia > 0:
                callout(
                    f"El acumulado cierra en <b style='color:#FFFFFF'>${ultimo_acum:,.0f}</b>, pero la tendencia "
                    f"de los últimos meses es <b style='color:#2ECC71'>al alza</b>.",
                    color='#FFB627'
                )
            else:
                callout(
                    "El acumulado es negativo y la tendencia se mantiene.",
                    color='#FFB627'
                )

    # ── Tabla detallada ───────────────────────────────────────────────────────

    st.markdown("---")
    col_tit, col_filt = st.columns([2, 3])
    with col_tit:
        st.markdown("### Detalle de Datos")
    with col_filt:
        cuentas_tabla_opts = sorted(filtrado['cuenta'].astype(str).unique().tolist())
        cuentas_tabla_sel  = st.multiselect(
            "cuenta_detalle",
            options=cuentas_tabla_opts,
            default=[],
            placeholder="Filtrar por sede — muestra todas si no seleccionas",
            key="detalle_cuentas_widget",
            label_visibility="collapsed",
        )

    base_filtrado = (
        filtrado if not cuentas_tabla_sel
        else filtrado[filtrado['cuenta'].astype(str).isin(cuentas_tabla_sel)]
    )

    tabla = base_filtrado[[
        'cuenta', 'comercializador', 'direccion', 'mes', 'consumo',
        'tarifa_op', 'tarifa_bia', 'ahorro_bruto',
    ]].copy()

    tabla.columns = [
        'Sede', 'Comercializador', 'Dirección', 'Mes', 'Consumo (kWh)',
        'Tarifa Operador ($/kWh)', 'Tarifa BIA ($/kWh)', 'Ahorro en Tarifa ($)',
    ]

    tabla['Consumo (kWh)']             = tabla['Consumo (kWh)'].apply(lambda x: f"{x:,.0f}")
    tabla['Tarifa Operador ($/kWh)']   = tabla['Tarifa Operador ($/kWh)'].apply(lambda x: f"${x:.4f}")
    tabla['Tarifa BIA ($/kWh)']        = tabla['Tarifa BIA ($/kWh)'].apply(lambda x: f"${x:.4f}")
    tabla['Ahorro en Tarifa ($)']      = tabla['Ahorro en Tarifa ($)'].apply(lambda x: f"${x:,.0f}")

    st.dataframe(tabla, use_container_width=True, hide_index=True)
    st.download_button("📥 Descargar como CSV", tabla.to_csv(index=False),
                       "dashboard_polloaldia.csv", "text/csv")

else:
    st.warning("No hay registros que coincidan con los filtros seleccionados.")

# ── Footer ────────────────────────────────────────────────────────────────────

st.markdown("---")
n_sedes     = df['cuenta'].nunique()
n_registros = len(df)
st.markdown(f"""
<div style='text-align:center;color:#8C9BB0;font-size:0.9em'>
    Dashboard Energético • Pollo al Día • Ene – Abr 2026 • {n_sedes} Sedes • {n_registros} Registros
</div>
""", unsafe_allow_html=True)
