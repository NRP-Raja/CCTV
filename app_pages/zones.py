import streamlit as st

from cctv.config import MotionZone
from cctv.ui_helpers import get_repository


repo = get_repository()
st.title("Zones and alerts")
zones = repo.get_setting("motion_zones", [])

with st.grid(2, min_column_width=360, gap="medium"):
    with st.container():
        st.subheader("Motion zones")
        if zones:
            for index, zone in enumerate(zones):
                with st.container(border=True):
                    st.write(f"**{zone['name']}** · {zone['mode'].title()}")
                    st.caption(
                        f"x {zone['x_pct']:.0f}% · y {zone['y_pct']:.0f}% · "
                        f"{zone['width_pct']:.0f}% × {zone['height_pct']:.0f}%"
                    )
                    if st.button(
                        "Remove",
                        key=f"remove_zone_{index}",
                        icon=":material/delete:",
                        width="stretch",
                    ):
                        zones.pop(index)
                        repo.set_setting("motion_zones", zones)
                        st.rerun()
        else:
            st.info("No zones configured. Without an included zone, the whole frame is analysed.")

        with st.form("add_zone"):
            st.subheader("Add a rectangular zone")
            name = st.text_input("Zone name", max_chars=40)
            mode = st.selectbox("Mode", ["include", "exclude"])
            x_pct = st.slider("Left position (%)", 0, 99, 0)
            y_pct = st.slider("Top position (%)", 0, 99, 0)
            width_pct = st.slider("Width (%)", 1, 100 - x_pct, min(40, 100 - x_pct))
            height_pct = st.slider("Height (%)", 1, 100 - y_pct, min(40, 100 - y_pct))
            submitted = st.form_submit_button("Add zone", icon=":material/add:")

        if submitted:
            try:
                new_zone = MotionZone(name, x_pct, y_pct, width_pct, height_pct, mode)
                if len(zones) >= 10:
                    raise ValueError("A maximum of 10 zones is supported.")
                repo.set_setting("motion_zones", [*zones, new_zone.__dict__])
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    with st.container():
        st.subheader("Alerts")
        if "away_mode_widget" not in st.session_state:
            st.session_state.away_mode_widget = bool(repo.get_setting("away_mode", False))
        away_mode = st.toggle("Away mode", key="away_mode_widget")
        repo.set_setting("away_mode", away_mode)
        st.caption(
            "When armed, human movement creates an alert and switches on the simulated light. "
            "No physical devices or network services are contacted."
        )
        st.metric("Virtual light", "On" if st.session_state.get("virtual_light_on", False) else "Off")
        st.write("Human movement → alert and simulated light")
        st.write("Pet, vehicle or unknown movement → event log only")
        st.caption("The simulated light remains on for five source-video seconds after an event ends.")
