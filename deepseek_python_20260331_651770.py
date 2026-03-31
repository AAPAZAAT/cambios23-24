"""
Interactive Dashboard for Land Cover Change Analysis (2023-2024)
Versión para Streamlit Cloud
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from data_processor import LandCoverProcessor
import os

# Configuración de la página
st.set_page_config(
    page_title="Dashboard Cambio de Cobertura 2023-2024",
    page_icon="🌱",
    layout="wide"
)

# Título del dashboard
st.title("🌱 Dashboard de Cambio de Cobertura")
st.markdown("### Análisis de cambios entre 2023 y 2024")
st.markdown("---")

# Cargar datos
@st.cache_data
def load_data():
    excel_path = "2023 - 2024.xlsx"
    if os.path.exists(excel_path):
        processor = LandCoverProcessor(excel_path).load_data()
        return processor
    else:
        st.error(f"No se encontró el archivo {excel_path}")
        return None

processor = load_data()

if processor:
    # Obtener datos procesados
    balance_df = processor.get_balance_dataframe()
    transitions_df = processor.get_transitions_dataframe()
    summary_stats = processor.get_summary_stats()
    sankey_data = processor.get_sankey_data(threshold=500)
    
    # ==================== MÉTRICAS PRINCIPALES ====================
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            label="📈 Ganancias Totales",
            value=f"{summary_stats['total_gains']:,.0f} ha",
            delta=None
        )
    
    with col2:
        st.metric(
            label="📉 Pérdidas Totales",
            value=f"{summary_stats['total_losses']:,.0f} ha",
            delta=None
        )
    
    with col3:
        net_change = summary_stats['net_change']
        delta_color = "normal" if net_change >= 0 else "inverse"
        st.metric(
            label="⚖️ Cambio Neto",
            value=f"{net_change:,.0f} ha",
            delta=f"{net_change:+,.0f} ha",
            delta_color=delta_color
        )
    
    with col4:
        st.metric(
            label="📊 Categorías",
            value=f"{summary_stats['categories_count']}",
            delta=None
        )
    
    st.markdown("---")
    
    # ==================== TOP GANADORES Y PERDEDORES ====================
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🏆 Top 5 Coberturas con Mayor Ganancia")
        gain_df = pd.DataFrame(summary_stats['top_gainers'], columns=['Cobertura', 'Hectáreas'])
        st.dataframe(gain_df, use_container_width=True, hide_index=True)
    
    with col2:
        st.subheader("⚠️ Top 5 Coberturas con Mayor Pérdida")
        loss_df = pd.DataFrame(summary_stats['top_losers'], columns=['Cobertura', 'Hectáreas'])
        st.dataframe(loss_df, use_container_width=True, hide_index=True)
    
    st.markdown("---")
    
    # ==================== GRÁFICO DE BALANCE ====================
    st.subheader("📊 Balance de Cambios por Cobertura")
    
    fig_balance = go.Figure()
    
    # Barras de ganancias
    fig_balance.add_trace(go.Bar(
        x=balance_df['Categoría'],
        y=balance_df['Ganancias (ha)'],
        name='Ganancias',
        marker_color='#27ae60',
        text=balance_df['Ganancias (ha)'].apply(lambda x: f'{x:,.0f}'),
        textposition='outside'
    ))
    
    # Barras de pérdidas
    fig_balance.add_trace(go.Bar(
        x=balance_df['Categoría'],
        y=balance_df['Pérdidas (ha)'],
        name='Pérdidas',
        marker_color='#e74c3c',
        text=balance_df['Pérdidas (ha)'].apply(lambda x: f'{x:,.0f}'),
        textposition='outside'
    ))
    
    # Línea de cambio neto
    fig_balance.add_trace(go.Scatter(
        x=balance_df['Categoría'],
        y=balance_df['Cambio Neto (ha)'],
        name='Cambio Neto',
        mode='lines+markers',
        line=dict(color='#3498db', width=3),
        marker=dict(size=10),
        yaxis='y2'
    ))
    
    fig_balance.update_layout(
        title='Ganancias, Pérdidas y Cambio Neto por Cobertura',
        xaxis_title='Cobertura',
        yaxis_title='Hectáreas',
        yaxis2=dict(
            title='Cambio Neto (ha)',
            overlaying='y',
            side='right'
        ),
        barmode='group',
        height=500,
        showlegend=True,
        hovermode='x unified'
    )
    
    fig_balance.update_xaxes(tickangle=45)
    
    st.plotly_chart(fig_balance, use_container_width=True)
    
    st.markdown("---")
    
    # ==================== DIAGRAMA SANKEY ====================
    st.subheader("🔄 Flujos de Cambio entre Coberturas")
    st.caption("Diagrama de Sankey mostrando los flujos significativos (>500 ha)")
    
    if sankey_data['nodes'] and sankey_data['links']:
        fig_sankey = go.Figure(data=[go.Sankey(
            node=dict(
                pad=15,
                thickness=20,
                line=dict(color="black", width=0.5),
                label=sankey_data['nodes'],
                color="lightblue"
            ),
            link=dict(
                source=[link['source'] for link in sankey_data['links']],
                target=[link['target'] for link in sankey_data['links']],
                value=[link['value'] for link in sankey_data['links']],
                hovertemplate='De %{source.label} a %{target.label}<br>%{value:,.0f} ha<extra></extra>'
            )
        )])
        
        fig_sankey.update_layout(
            title="Flujos de Cambio entre Coberturas (>500 ha)",
            height=600,
            font=dict(size=10)
        )
        
        st.plotly_chart(fig_sankey, use_container_width=True)
    else:
        st.info("No hay transiciones significativas para mostrar en el diagrama Sankey")
    
    st.markdown("---")
    
    # ==================== TABLA DE TRANSICIONES ====================
    st.subheader("📋 Transiciones Significativas")
    
    if not transitions_df.empty:
        # Formatear la tabla para mejor visualización
        display_df = transitions_df.head(20).copy()
        display_df.columns = ['De', 'A', 'Área (ha)', 'Tipo']
        display_df['Área (ha)'] = display_df['Área (ha)'].apply(lambda x: f"{x:,.2f}")
        
        # Aplicar estilos condicionales
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Tipo": st.column_config.Column(
                    "Tipo",
                    help="Ganancia o Pérdida",
                    width="small"
                )
            }
        )
        st.caption(f"Mostrando las 20 transiciones más significativas de {len(transitions_df)} totales")
    else:
        st.info("No hay transiciones significativas para mostrar")
    
    st.markdown("---")
    
    # ==================== INSTRUCCIONES ====================
    with st.expander("📌 Instrucciones para Actualizar Datos"):
        st.markdown("""
        **Cómo actualizar los datos:**
        
        1. Reemplazar el archivo `2023 - 2024.xlsx` en la carpeta del proyecto
        2. Mantener el mismo formato de matriz de doble entrada:
           - Filas: coberturas originales (2023)
           - Columnas: coberturas nuevas (2024)
           - Valores positivos = ganancias
           - Valores negativos = pérdidas
        3. En Streamlit Cloud, los datos se actualizan automáticamente al hacer push a GitHub
        4. Si ejecutas localmente, reinicia la aplicación con `Ctrl+C` y luego `streamlit run streamlit_app.py`
        
        **Formato esperado del archivo Excel:**
        
        | De \\ A | Categoría A | Categoría B | Categoría C |
        |---------|-------------|-------------|-------------|
        | Categoría A | 0 | -100 | 50 |
        | Categoría B | 75 | 0 | -200 |
        | Categoría C | -25 | 150 | 0 |
        """)
    
    # Footer
    st.markdown("---")
    st.markdown(
        "<p style='text-align: center; color: gray;'>Dashboard desarrollado para análisis de cambio de cobertura 2023-2024</p>",
        unsafe_allow_html=True
    )

else:
    st.error("No se pudieron cargar los datos. Verifica que el archivo Excel esté en la ubicación correcta.")