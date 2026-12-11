import streamlit as st
import networkx as nx
import plotly.graph_objects as go

st.set_page_config(page_title="Woxsen Campus Navigator", page_icon="🧭", layout="wide")
st.title("🧭 Woxsen Smart Campus Navigator")
st.write("Choose two campus locations and find the shortest route.")

MAP_URL = "https://woxsen.edu.in/uploads/A20230612062443.webp"
LOCATIONS = [
    "Main Entrance", "Parking", "Academic Block", "Central Library",
    "Trade Tower", "Admin Block", "Gateway", "Hostel Towers",
    "Student Hostels A-F", "Oval Dining Hall", "Amphitheatre", "SportX",
    "The League", "RACE", "Swimming Pool", "Care & Cure (Medical Facility)",
    "Cup of Joe Cafe", "Rise Cafe"
]

if "campus_edges" not in st.session_state:
    st.session_state.campus_edges = []

def make_graph(edges):
    graph = nx.Graph()
    for start, end, metres in edges:
        graph.add_edge(start, end, weight=metres)
    return graph

def draw_graph(graph, route=None):
    nodes = list(graph.nodes())

    if not nodes:
        return None

    positions = nx.spring_layout(graph, seed=7, k=1.2)

    route_edges = set()
    if route and len(route) > 1:
        route_edges = {
            frozenset((route[i], route[i + 1]))
            for i in range(len(route) - 1)
        }

    fig = go.Figure()

    normal_x, normal_y = [], []
    route_x, route_y = [], []
    label_x, label_y, edge_labels = [], [], []

    for a, b, data in graph.edges(data=True):
        x0, y0 = positions[a]
        x1, y1 = positions[b]

        if frozenset((a, b)) in route_edges:
            route_x.extend([x0, x1, None])
            route_y.extend([y0, y1, None])
        else:
            normal_x.extend([x0, x1, None])
            normal_y.extend([y0, y1, None])

        label_x.append((x0 + x1) / 2)
        label_y.append((y0 + y1) / 2)
        edge_labels.append(f"{data.get('weight', 0):g} m")

    # Alternative connections: grey dashed lines
    if normal_x:
        fig.add_trace(go.Scatter(
            x=normal_x, y=normal_y,
            mode="lines",
            line=dict(color="#A7A7A7", width=2, dash="dash"),
            hoverinfo="none"
        ))

    # Shortest route: green solid line
    if route_x:
        fig.add_trace(go.Scatter(
            x=route_x, y=route_y,
            mode="lines",
            line=dict(color="#20B26B", width=5),
            hoverinfo="none"
        ))

    # Distance labels
    fig.add_trace(go.Scatter(
        x=label_x, y=label_y,
        mode="text",
        text=edge_labels,
        textposition="top center",
        textfont=dict(size=12, color="#444444"),
        hoverinfo="none"
    ))

    # Starting point, destination and other locations
    colors = []
    for node in nodes:
        if route and node == route[0]:
            colors.append("#2697DE")
        elif route and node == route[-1]:
            colors.append("#E05252")
        else:
            colors.append("#273648")

    fig.add_trace(go.Scatter(
        x=[positions[n][0] for n in nodes],
        y=[positions[n][1] for n in nodes],
        mode="markers+text",
        text=[str(n) for n in nodes],
        textposition="top center",
        textfont=dict(size=13, color="#222222"),
        marker=dict(
            size=15,
            color=colors,
            line=dict(width=1, color="white")
        ),
        hovertemplate="%{text}<extra></extra>"
    ))

    fig.update_layout(
        height=550,
        margin=dict(l=20, r=20, t=35, b=20),
        paper_bgcolor="white",
        plot_bgcolor="white",
        showlegend=False
    )

    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x")

    return fig

with st.expander("View the public Woxsen campus map"):
    st.image(MAP_URL, use_container_width=True)
    st.markdown("[Open Woxsen's campus layout page](https://woxsen.edu.in/campus-life/campus-layout/)")

st.info("This graph is schematic, not a measured campus map. Add only pedestrian connections and distances you have verified. The public map provides place names, not verified walking routes or measurements.")
st.header("1. Add verified walking connections")
c1, c2 = st.columns(2)
with c1: from_place = st.selectbox("From location", LOCATIONS)
with c2: to_place = st.selectbox("Connect to", [p for p in LOCATIONS if p != from_place])
distance = st.number_input("Walking distance (metres)", min_value=0.1, value=10.0, step=1.0)
if st.button("Add connection", type="primary"):
    pair = {from_place, to_place}
    if any({a,b} == pair for a,b,_ in st.session_state.campus_edges):
        st.warning("That connection already exists. Clear connections before correcting it.")
    else:
        st.session_state.campus_edges.append((from_place, to_place, float(distance)))
        st.success(f"Added {from_place} ↔ {to_place}: {distance:g} m")
if st.session_state.campus_edges:
    st.subheader("Saved connections")
    for i, (a,b,d) in enumerate(st.session_state.campus_edges, 1): st.write(f"{i}. **{a}** ↔ **{b}** — {d:g} m")
    if st.button("Clear all connections"):
        st.session_state.campus_edges = []; st.rerun()
else:
    st.caption("No connections added yet.")

st.divider()
st.header("2. Find the shortest route")
graph = make_graph(st.session_state.campus_edges)
if graph.number_of_edges() > 0:
    places = sorted(graph.nodes, key=str.casefold)
    c1, c2 = st.columns(2)
    with c1: start = st.selectbox("Starting location", places)
    with c2: end = st.selectbox("Destination", [p for p in places if p != start])
    if st.button("Find shortest route"):
        try:
            route = nx.shortest_path(graph, start, end, weight="weight")
            total = nx.shortest_path_length(graph, start, end, weight="weight")
            st.success("Shortest route found!")
            st.write(" → ".join(route))
            m1, m2 = st.columns(2)
            m1.metric("Total distance", f"{total:g} m")
            m2.metric("Path segments", len(route)-1)
            st.plotly_chart(draw_graph(graph, route), use_container_width=True)
        except nx.NetworkXNoPath:
            st.error("No connected route exists. Add the missing verified connections.")
    st.subheader("Campus connection graph")
    st.plotly_chart(draw_graph(graph), use_container_width=True)
else:
    st.caption("Add at least one connection to see the graph. Add connected paths to calculate routes.")
st.caption("Student project prototype · Dijkstra shortest-path calculation using NetworkX.")
