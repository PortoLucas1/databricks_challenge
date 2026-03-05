"""
Cross-Sales Genie App — Tax Services
Ask Genie to find similar customers and suggest products for the sales team.
Genie is embedded via the Databricks Genie API (space_id from app resource).
"""
import os
import streamlit as st
from databricks.sdk import WorkspaceClient

# Page config
st.set_page_config(
    page_title="Cross-Sales Assistant",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom styling for tax / professional look
st.markdown("""
<style>
    .stApp { background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%); }
    h1 { color: #e2e8f0; font-weight: 700; }
    h2, h3 { color: #94a3b8; }
    .genie-response { 
        background: #1e293b; 
        border-radius: 12px; 
        padding: 1.25rem; 
        margin: 1rem 0; 
        border-left: 4px solid #38bdf8;
        color: #e2e8f0;
    }
    .user-msg { 
        background: #334155; 
        border-radius: 12px; 
        padding: 1rem; 
        margin: 0.5rem 0;
        color: #cbd5e1;
    }
    .stTextInput > div > div > input { background: #1e293b; color: #e2e8f0; }
    .stSelectbox > div > div { background: #1e293b; color: #e2e8f0; }
</style>
""", unsafe_allow_html=True)


def get_genie_client():
    """WorkspaceClient uses app-injected credentials (DATABRICKS_CLIENT_ID, DATABRICKS_CLIENT_SECRET)."""
    return WorkspaceClient()


def get_genie_space_id():
    space_id = os.environ.get("GENIE_SPACE_ID")
    if not space_id:
        st.error("GENIE_SPACE_ID is not set. Add a Genie space resource to this app and redeploy.")
        return None
    return space_id


def extract_response_text(message) -> str:
    """Extract displayable text from a GenieMessage (attachments)."""
    if not message or not getattr(message, "attachments", None):
        return ""
    parts = []
    for att in message.attachments:
        if hasattr(att, "text") and att.text and hasattr(att.text, "content"):
            parts.append(att.text.content)
    return "\n\n".join(parts) if parts else "(No text in response)"


def ask_genie(w: WorkspaceClient, space_id: str, content: str, conversation_id: str = None):
    """Send a prompt to Genie and return (response_message, conversation_id, error_str)."""
    try:
        if conversation_id is None:
            msg = w.genie.start_conversation_and_wait(space_id=space_id, content=content)
        else:
            msg = w.genie.create_message_and_wait(
                space_id=space_id, conversation_id=conversation_id, content=content
            )
        conv_id = getattr(msg, "conversation_id", None) or conversation_id
        return msg, conv_id, None
    except Exception as e:
        return None, conversation_id, str(e)


# Sidebar: quick prompts and context
with st.sidebar:
    st.header("Cross-Sales Genie")
    st.caption("Tax services • Similar customers & product suggestions")
    st.divider()
    st.markdown("**Try asking Genie:**")
    if st.button("Show 3 similar customers to the one I select"):
        st.session_state.suggested_prompt = (
            "For the customer I selected, show me 3 similar customers from the customers table, "
            "based on industry, segment, and revenue_bucket. List their company_name, industry, segment."
        )
    if st.button("Suggest 3 products for the selected customer"):
        st.session_state.suggested_prompt = (
            "For the customer I selected, suggest 3 products from the products table that the sales team "
            "can propose, using product_recommendations and customer_subscriptions. Explain why each product fits."
        )
    if st.button("Both: similar customers + product suggestions"):
        st.session_state.suggested_prompt = (
            "For the customer I selected: (1) List 3 similar customers with company_name, industry, segment. "
            "(2) Suggest 3 products we can propose to this customer, with a short reason for each."
        )

# Main area
st.title("Cross-Sales Assistant")
st.markdown("Select a customer and ask **Genie** to find similar customers and suggest products for your sales team.")

space_id = get_genie_space_id()
if not space_id:
    st.stop()

# Initialize session state for conversation
if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "suggested_prompt" not in st.session_state:
    st.session_state.suggested_prompt = ""

# Optional: customer selector (could be wired to a real table; here we use a placeholder list)
customer_options = [
    "Acme Manufacturing Ltd (C001)",
    "Beta Tech Inc (C002)",
    "Gamma Pharma SA (C003)",
    "Delta Retail Corp (C004)",
    "Epsilon Energy LLC (C005)",
    "Zeta Logistics GmbH (C006)",
    "Mu Financial Services (C012)",
    "Sigma Aerospace (C018)",
]
selected = st.selectbox(
    "Select a customer (for context in your question)",
    options=["— None / I'll type the name —"] + customer_options,
    key="customer_select",
)

# Pre-fill prompt from suggestion
prompt = st.text_area(
    "Ask Genie (e.g. “Show 3 similar customers to Acme Manufacturing and suggest 3 products we can offer them”)",
    value=st.session_state.suggested_prompt,
    height=120,
    key="prompt_input",
)
# Clear suggestion after use
if st.session_state.suggested_prompt:
    st.session_state.suggested_prompt = ""

if st.button("Send to Genie", type="primary") and prompt.strip():
    with st.spinner("Genie is thinking…"):
        w = get_genie_client()
        msg, conv_id, err = ask_genie(
            w, space_id, prompt.strip(), st.session_state.conversation_id
        )
        if conv_id:
            st.session_state.conversation_id = conv_id
        if msg:
            text = extract_response_text(msg)
            st.session_state.messages.append(("user", prompt.strip()))
            st.session_state.messages.append(("genie", text))
        else:
            st.session_state.messages.append(("user", prompt.strip()))
            fallback = "Sorry, Genie could not respond. Check that the Genie space has the cross_sales tables and try again."
            if err:
                fallback += f" Error: {err}"
            st.session_state.messages.append(("genie", fallback))

# Show conversation history
for role, content in st.session_state.messages:
    if role == "user":
        st.markdown(f'<div class="user-msg">**You:** {content}</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="genie-response">**Genie:**</div>', unsafe_allow_html=True)
        st.markdown(content)

if not st.session_state.messages:
    st.info(
        "Select a customer above (optional), then type your question or use a suggestion from the sidebar and click **Send to Genie**."
    )
