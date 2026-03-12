import streamlit as st
import requests

# Point to your running FastAPI server
API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Math Knowledge Base", page_icon="📐", layout="wide")

st.title("📐 Math Knowledge Engine")
st.markdown("Welcome to your PostgreSQL-powered math database!")

# --- HELPER FUNCTIONS ---
@st.cache_data(ttl=10)
def fetch_data(endpoint):
    """Fetches data from the API and caches it for speed."""
    try:
        response = requests.get(f"{API_URL}/{endpoint}")
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Failed to connect to API: {e}")
        return []

def post_data(endpoint, payload):
    """Sends new data to the API with Pylance-safe error handling."""
    try:
        res = requests.post(f"{API_URL}/{endpoint}", json=payload)
        res.raise_for_status()
        st.success("Successfully saved!")
        st.cache_data.clear() 
    except requests.exceptions.RequestException as e:
        st.error(f"Error saving data: {e}")
        error_response = e.response
        if error_response is not None:
            try:
                st.error(error_response.json())
            except ValueError:
                st.error(error_response.text)

# --- TABS ---
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📝 Questions", 
    "🛠️ Tools", 
    "⚠️ Mistakes", 
    "➕ Create New", 
    "📄 Generate Worksheet"
])

# === TAB 1: QUESTIONS ===
with tab1:
    st.subheader("Question Bank")
    questions = fetch_data("questions")
    
    if not questions:
        st.info("No questions found in the database. Add some via the API!")
    else:
        for q in questions:
            with st.expander(f"**{q.get('topic', 'General')}** - {q.get('id')}"):
                st.write(f"**Given:** {q.get('given', 'N/A')}")
                st.write(f"**To Prove:** {q.get('to_prove', 'N/A')}")
                
                if q.get('tools'):
                    st.markdown("**Linked Tools:**")
                    for tool in q['tools']:
                        st.caption(f"- {tool['name']}: {tool['statement']}")
                        
                if q.get('mistakes'):
                    st.markdown("**Linked Mistakes:**")
                    for mistake in q['mistakes']:
                        st.caption(f"- {mistake['name']}: {mistake['description']}")

# === TAB 2: TOOLS ===
with tab2:
    st.subheader("Theorems & Tools")
    tools = fetch_data("tools")
    for t in tools:
        with st.container(border=True):
            st.markdown(f"**{t['name']}** (`{t['id']}`)")
            st.write(t['statement'])

# === TAB 3: MISTAKES ===
with tab3:
    st.subheader("Common Mistakes")
    mistakes = fetch_data("mistakes")
    for m in mistakes:
        with st.container(border=True):
            st.markdown(f"**{m['name']}** (`{m['id']}`)")
            st.write(f"*Error:* {m['description']}")
            if m.get('remedy'):
                st.write(f"*Fix:* {m['remedy']}")

# === TAB 4: CREATE NEW (FORMS & LIVE PREVIEW) ===
with tab4:
    st.subheader("Add to Knowledge Base")
    
    # --- Live SVG Typst Preview ---
    st.markdown("**Live Math Preview**")
    preview_code = st.text_area("Test your Typst syntax here (e.g., $integral_0^1 x^2 dif x$)", height=100)

    if st.button("Render Preview"):
        if preview_code:
            try:
                res = requests.post(f"{API_URL}/preview", json={"typst_code": preview_code})
                res.raise_for_status()
                svg_data = res.json().get("svg")
                
                # Render SVG with a white background so math is visible in Dark Mode
                clean_svg = svg_data.split("?>")[-1] if "?>" in svg_data else svg_data
                st.markdown(f"<div style='background-color: white; padding: 10px; border-radius: 5px; color: black;'>{clean_svg}</div>", unsafe_allow_html=True)
            except requests.exceptions.RequestException as e:
                error_res = getattr(e, 'response', None)
                st.error(f"Render failed: {error_res.json() if error_res else e}")
                
    st.divider()

    # --- Creation Forms ---
    create_type = st.radio("What do you want to create?", ["Tool", "Mistake", "Question"], horizontal=True)

    if create_type == "Tool":
        with st.form("tool_form"):
            t_id = st.text_input("ID (e.g., tool-pythagoras)")
            t_name = st.text_input("Name")
            t_short = st.text_input("Short Name (Optional)")
            t_statement = st.text_area("Statement / Content")
            
            if st.form_submit_button("Save Tool"):
                payload = {"id": t_id, "name": t_name, "short_name": t_short, "statement": t_statement}
                post_data("tools", payload)

    elif create_type == "Mistake":
        with st.form("mistake_form"):
            m_id = st.text_input("ID (e.g., err-sign)")
            m_name = st.text_input("Name")
            m_desc = st.text_area("Description")
            m_sev = st.selectbox("Severity", ["Minor", "Moderate", "Critical"])
            m_rem = st.text_area("Remedy (Optional)")
            
            if st.form_submit_button("Save Mistake"):
                payload = {"id": m_id, "name": m_name, "description": m_desc, "severity": m_sev, "remedy": m_rem}
                post_data("mistakes", payload)

    elif create_type == "Question":
        all_tools = fetch_data("tools")
        all_mistakes = fetch_data("mistakes")
        
        tool_options = {t['id']: f"{t['name']} ({t['id']})" for t in all_tools}
        mistake_options = {m['id']: f"{m['name']} ({m['id']})" for m in all_mistakes}

        with st.form("question_form"):
            q_id = st.text_input("ID (e.g., qn-algebra-01)")
            
            col1, col2 = st.columns(2)
            with col1:
                q_topic = st.text_input("Topic")
                q_year = st.number_input("Year", min_value=2000, max_value=2100, value=2026)
            with col2:
                q_lecturer = st.text_input("Lecturer", value="Asaf")
            
            q_given = st.text_area("Given (Use Typst math formatting)")
            q_prove = st.text_area("To Prove (Use Typst math formatting)")
            q_hint = st.text_area("Hint (Optional)")

            st.markdown("**Link Knowledge Graph**")
            selected_tools = st.multiselect("Select Linked Tools", options=list(tool_options.keys()), format_func=lambda x: tool_options[x])
            selected_mistakes = st.multiselect("Select Common Mistakes", options=list(mistake_options.keys()), format_func=lambda x: mistake_options[x])
            
            if st.form_submit_button("Save Question"):
                payload = {
                    "id": q_id,
                    "topic": q_topic,
                    "year": q_year,
                    "lecturer": q_lecturer,
                    "given": q_given,
                    "to_prove": q_prove,
                    "hint": q_hint,
                    "tool_ids": selected_tools,
                    "mistake_ids": selected_mistakes
                }
                post_data("questions", payload)

# === TAB 5: GENERATE WORKSHEET ===
with tab5:
    st.subheader("Generate PDF Worksheet")
    questions = fetch_data("questions")
    
    if not questions:
        st.info("No questions available. Add some to the database first!")
    else:
        worksheet_title = st.text_input("Worksheet Title", value="עבודת כיתה - מתמטיקה")
        
        # Select multiple questions to include in the PDF
        question_options = {q['id']: f"{q.get('topic', 'General')} | {q.get('id')}" for q in questions}
        selected_worksheet_qs = st.multiselect(
            "Select Questions for Worksheet", 
            options=list(question_options.keys()), 
            format_func=lambda x: question_options[x]
        )
        
        if st.button("Generate PDF"):
            if not selected_worksheet_qs:
                st.warning("Please select at least one question.")
            else:
                with st.spinner("Compiling Typst PDF..."):
                    try:
                        payload = {
                            "title": worksheet_title,
                            "question_ids": selected_worksheet_qs
                        }
                        # Make the API call to generate the PDF
                        response = requests.post(f"{API_URL}/generate-worksheet", json=payload)
                        response.raise_for_status()
                        
                        # Show download button directly in the UI
                        st.success("Worksheet compiled successfully!")
                        st.download_button(
                            label="⬇️ Download PDF Worksheet",
                            data=response.content,
                            file_name=f"{worksheet_title}.pdf",
                            mime="application/pdf"
                        )
                    except requests.exceptions.RequestException as e:
                        st.error(f"Failed to generate worksheet. Make sure the backend endpoint is running: {e}")