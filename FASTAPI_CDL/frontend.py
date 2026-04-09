import streamlit as st
import requests
import base64
import urllib.parse

API_BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Simple Social", layout="wide")

if "token" not in st.session_state:
    st.session_state.token = None
if "user" not in st.session_state:
    st.session_state.user = None


def get_headers():
    if st.session_state.token:
        return {"Authorization": f"Bearer {st.session_state.token}"}
    return {}


def get_error_message(response, fallback="Request failed"):
    try:
        data = response.json()
        if isinstance(data, dict):
            return data.get("detail", str(data))
        return str(data)
    except Exception:
        return response.text or fallback


def login_page():
    st.title("🚀 Welcome to Simple Social")

    email = st.text_input("Email:")
    password = st.text_input("Password:", type="password")

    if email and password:
        col1, col2 = st.columns(2)

        with col1:
            if st.button("Login", type="primary", use_container_width=True):
                login_data = {"username": email, "password": password}
                try:
                    response = requests.post(
                        f"{API_BASE_URL}/auth/jwt/login",
                        data=login_data,
                        timeout=20,
                    )

                    if response.status_code == 200:
                        token_data = response.json()
                        st.session_state.token = token_data["access_token"]

                        user_response = requests.get(
                            f"{API_BASE_URL}/users/me",
                            headers=get_headers(),
                            timeout=20,
                        )

                        if user_response.status_code == 200:
                            st.session_state.user = user_response.json()
                            st.rerun()
                        else:
                            st.error(f"Failed to get user info: {get_error_message(user_response)}")
                    else:
                        st.error(f"Login failed: {get_error_message(response, 'Invalid email or password')}")
                except requests.exceptions.ConnectionError:
                    st.error("Backend is not running on http://127.0.0.1:8000")
                except requests.exceptions.RequestException as e:
                    st.error(f"Request failed: {e}")

        with col2:
            if st.button("Sign Up", type="secondary", use_container_width=True):
                signup_data = {"email": email, "password": password}
                try:
                    response = requests.post(
                        f"{API_BASE_URL}/auth/register",
                        json=signup_data,
                        timeout=20,
                    )

                    if response.status_code == 201:
                        st.success("Account created! Click Login now.")
                    else:
                        st.error(f"Registration failed: {get_error_message(response)}")
                except requests.exceptions.ConnectionError:
                    st.error("Backend is not running on http://127.0.0.1:8000")
                except requests.exceptions.RequestException as e:
                    st.error(f"Request failed: {e}")
    else:
        st.info("Enter your email and password above")


def upload_page():
    st.title("📸 Share Something")

    uploaded_file = st.file_uploader(
        "Choose media",
        type=["png", "jpg", "jpeg", "mp4", "avi", "mov", "mkv", "webm"],
    )
    caption = st.text_area("Caption:", placeholder="What's on your mind?")

    if uploaded_file and st.button("Share", type="primary"):
        with st.spinner("Uploading..."):
            files = {
                "file": (
                    uploaded_file.name,
                    uploaded_file.getvalue(),
                    uploaded_file.type,
                )
            }
            data = {"caption": caption}

            try:
                response = requests.post(
                    f"{API_BASE_URL}/upload",
                    files=files,
                    data=data,
                    headers=get_headers(),
                    timeout=120,
                )

                if response.status_code == 200:
                    st.success("Posted!")
                    st.rerun()
                else:
                    st.error(f"Upload failed: {get_error_message(response)}")
            except requests.exceptions.ConnectionError:
                st.error("Backend is not running on http://127.0.0.1:8000")
            except requests.exceptions.RequestException as e:
                st.error(f"Upload request failed: {e}")


def encode_text_for_overlay(text):
    if not text:
        return ""
    base64_text = base64.b64encode(text.encode("utf-8")).decode("utf-8")
    return urllib.parse.quote(base64_text)


def create_transformed_url(original_url, transformation_params="", caption=None):
    if caption:
        encoded_caption = encode_text_for_overlay(caption)
        text_overlay = f"l-text,ie-{encoded_caption},ly-N20,lx-20,fs-100,co-white,bg-000000A0,l-end"
        transformation_params = text_overlay

    if not transformation_params:
        return original_url

    parts = original_url.split("/")
    if len(parts) < 5:
        return original_url

    file_path = "/".join(parts[4:])
    base_url = "/".join(parts[:4])
    return f"{base_url}/tr:{transformation_params}/{file_path}"


def feed_page():
    st.title("🏠 Feed")

    try:
        response = requests.get(
            f"{API_BASE_URL}/feed",
            headers=get_headers(),
            timeout=20,
        )

        if response.status_code == 200:
            posts = response.json()["posts"]

            if not posts:
                st.info("No posts yet! Be the first to share something.")
                return

            for post in posts:
                st.markdown("---")

                col1, col2 = st.columns([4, 1])
                with col1:
                    st.markdown(f"**{post['email']}** • {post['created_at'][:10]}")
                with col2:
                    if post.get("is_owner", False):
                        if st.button("🗑️", key=f"delete_{post['id']}", help="Delete post"):
                            try:
                                delete_response = requests.delete(
                                    f"{API_BASE_URL}/posts/{post['id']}",
                                    headers=get_headers(),
                                    timeout=20,
                                )
                                if delete_response.status_code == 200:
                                    st.success("Post deleted!")
                                    st.rerun()
                                else:
                                    st.error(f"Failed to delete post: {get_error_message(delete_response)}")
                            except requests.exceptions.ConnectionError:
                                st.error("Backend is not running on http://127.0.0.1:8000")
                            except requests.exceptions.RequestException as e:
                                st.error(f"Delete request failed: {e}")

                caption = post.get("caption", "")
                if post["file_type"] == "image":
                    uniform_url = create_transformed_url(post["url"], "", caption)
                    st.image(uniform_url, width=300)
                else:
                    uniform_video_url = create_transformed_url(
                        post["url"],
                        "w-400,h-200,cm-pad_resize,bg-blurred"
                    )
                    st.video(uniform_video_url, width=300)
                    st.caption(caption)

                st.markdown("")
        else:
            st.error(f"Failed to load feed: {get_error_message(response)}")

    except requests.exceptions.ConnectionError:
        st.error("Backend is not running on http://127.0.0.1:8000")
    except requests.exceptions.RequestException as e:
        st.error(f"Feed request failed: {e}")


if st.session_state.user is None:
    login_page()
else:
    st.sidebar.title(f"👋 Hi {st.session_state.user['email']}!")

    if st.sidebar.button("Logout"):
        st.session_state.user = None
        st.session_state.token = None
        st.rerun()

    st.sidebar.markdown("---")
    page = st.sidebar.radio("Navigate:", ["🏠 Feed", "📸 Upload"])

    if page == "🏠 Feed":
        feed_page()
    else:
        upload_page()