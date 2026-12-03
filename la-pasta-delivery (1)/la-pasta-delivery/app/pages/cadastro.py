import streamlit as st

st.set_page_config(page_title="Acesso Restrito - La Pasta", initial_sidebar_state="collapsed")
st.warning("O cadastro de novos gerentes está desativado. Utilize o login padrão do gerente ou cadastre um funcionário da cozinha.")
if st.button("Voltar ao Login", type="primary"):
    st.switch_page("la_pasta_login.py")
