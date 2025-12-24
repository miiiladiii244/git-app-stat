import streamlit as st
import pandas as pd
import plotly.express as px
from git import Repo
import os
from datetime import datetime

st.set_page_config(page_title="Git Branch Stats", layout="wide")

st.title("Git Branch Statistics")

# Path to the repository
default_path = os.path.abspath(os.path.join(os.getcwd(), ".."))
repo_path = st.text_input("Git Repository Path", value=default_path)

@st.cache_resource
def load_repo(path):
    return Repo(path)

if repo_path:
    try:
        repo = load_repo(repo_path)
        st.success(f"Loaded repository at: {repo_path}")
    except Exception as e:
        st.error(f"Failed to load repository: {e}")
        st.info("Please ensure the path points to a valid git repository.")
        st.stop()
else:
    st.info("Please enter a path to a git repository.")
    st.stop()

# Get branches
try:
    branches = [h.name for h in repo.heads]
    if not branches:
        st.warning("No local branches found.")
        st.stop()
        
    selected_branch = st.selectbox("Select a Branch", branches)

    if selected_branch:
        st.header(f"Statistics for branch: {selected_branch}")
        
        with st.spinner("Analyzing commit history..."):
            commits_data = []
            
            # Iterate over commits
            limit = st.slider("Number of commits to analyze", min_value=10, max_value=5000, value=200)
            
            # Use git log directly to avoid gitpython parsing issues with some git versions
            # Format: |||COMMIT|||<hash>|<timestamp>|<message>
            log_args = [
                '--pretty=format:|||COMMIT|||%H|%ct|%s',
                '--numstat',
                f'-n {limit}',
                selected_branch
            ]
            
            commits_data = []
            try:
                log_output = repo.git.log(*log_args)
                
                lines = log_output.splitlines()
                current_commit = None
                
                for line in lines:
                    if line.startswith('|||COMMIT|||'):
                        if current_commit:
                            commits_data.append(current_commit)
                        
                        content = line[len('|||COMMIT|||'):]
                        parts = content.split('|', 2)
                        if len(parts) >= 2:
                            c_hash = parts[0]
                            c_ts = parts[1]
                            c_msg = parts[2] if len(parts) > 2 else ""
                            
                            current_commit = {
                                "hash": c_hash,
                                "date": datetime.fromtimestamp(int(c_ts)),
                                "message": c_msg,
                                "insertions": 0,
                                "deletions": 0,
                                "lines": 0
                            }
                    elif current_commit and line.strip():
                        # numstat line: <added> <deleted> <path>
                        parts = line.split(maxsplit=2)
                        if len(parts) == 3:
                            add, delete, _ = parts
                            try:
                                if add != '-':
                                    current_commit['insertions'] += int(add)
                                if delete != '-':
                                    current_commit['deletions'] += int(delete)
                            except ValueError:
                                pass
                
                if current_commit:
                    commits_data.append(current_commit)
                    
                # Calculate total lines changed per commit
                for c in commits_data:
                    c['lines'] = c['insertions'] + c['deletions']
                    
            except Exception as e:
                st.error(f"Failed to fetch commits: {e}")
                st.stop()
                
            df = pd.DataFrame(commits_data)
            
            if not df.empty:
                df['date'] = pd.to_datetime(df['date'])
                df = df.sort_values('date')
                
                # Cumulative lines added
                df['cumulative_insertions'] = df['insertions'].cumsum()

                # Metrics
                total_insertions = df['insertions'].sum()
                total_commits = len(df)
                
                # Calculate current total LOC
                total_loc = 0
                try:
                    # git grep -I -c "$" <branch> counts lines in non-binary files
                    output = repo.git.grep('-I', '-c', '-e', '$', selected_branch)
                    if output:
                        total_loc = sum(int(line.rsplit(':', 1)[1]) for line in output.splitlines() if ':' in line)
                except Exception:
                    pass

                col1, col2, col3 = st.columns(3)
                col1.metric("Total Commits Analyzed", total_commits)
                col2.metric("Total Lines Added", total_insertions)
                col3.metric("Current Total LOC", total_loc)

                # Chart 1: Lines Added per Commit over Time
                fig = px.bar(df, x='date', y='insertions', 
                             title="Lines Added per Commit",
                             hover_data=['message', 'hash'],
                             labels={'insertions': 'Lines Added', 'date': 'Commit Date'})
                st.plotly_chart(fig, use_container_width=True)
                
                # Chart 2: Cumulative Growth
                fig2 = px.line(df, x='date', y='cumulative_insertions', 
                               title="Cumulative Lines Added (Growth)",
                               markers=True,
                               labels={'cumulative_insertions': 'Total Lines Added', 'date': 'Commit Date'})
                st.plotly_chart(fig2, use_container_width=True)
                
                st.subheader("Commit Data")
                st.dataframe(df)
            else:
                st.warning("No commits found.")
except Exception as e:
    st.error(f"An error occurred: {e}")
