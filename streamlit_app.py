"""
Streamlit main app for FlyCasting simulator
"""
import pandas as pd
import streamlit as st

from flycastsim import (
    RodSection,
    animate_brick_spring,
    brick_spring_simple,
    plot_brick_spring,
    plot_swingweight_contributions,
)
from flycastsim import swingweight as estimate_swingweight
from flycastsim.rod import load_example_rods, load_measured_rods
from rod_profile_pages import (
    cast_page_enabled,
    stiffness_profiles_page,
    upload_fit_page,
    video_page_enabled,
)

#: Sections in workflow order.  The numbers are stable ids, not positions.
#: *Sample fly cast* is offered only when ``FLYCASTSIM_SHOW_CAST`` is on.
show_cast = cast_page_enabled()
show_video = video_page_enabled()
sections = [("Introduction", 0), ("Simple 1D model", 1),
            ("Rod parameters", 3)]
if show_video:
    sections.append(("Stroke from video", 4))
if show_cast:
    sections.append(("Sample fly cast", 2))

st.sidebar.title("Select section")
topic = st.sidebar.selectbox(
    "Select section",
    sections,
    format_func=lambda x: x[0],
    label_visibility="collapsed"
)

show_intro = st.sidebar.checkbox("Show intro?", value=True)

if topic[1] == 0:
    st.title("Flycast simulator")
    not_yet = "*Not yet available in this app.*"
    cast_step = ("*Available in **Sample fly cast**, which reproduces "
                 "**Cast #1** from The Rod & The Cast with one bundled "
                 "line, leader and stroke.*" if show_cast else not_yet)
    rod_use = (" — and use fitted rods in Cast #1" if show_cast else "")
    st.write(f"""
             This is the start of an open and free flycasting
             simulator.
             
             The simulator is both an app (which is probably what
             you are looking at) and a library which you can use
             and extend as you like.
             
             The simulator and library is a work in progress which
             will be  developed in an ad-hock fashion when I have
             the time and inspiration.
             
             #### The workflow
             The simulator is organised as five steps.  Step 1 stands on
             its own; steps 2–4 each produce parameters that step 5 uses.

             1. **Simple 1-D model** — a standalone brick-spring-car model
                for casting.  *Available in **Simple 1D model**.*
             1. **Rod characteristics** — a rod's *swingweight* (butt-axis
                moment of inertia), and its **stiffness and mass profiles**
                fitted to filmed bend tests, a tip-mass frequency test and
                the CCS point.  Compare the three measured rods or fit your
                own rod from uploaded data{rod_use}.
                *Available in **Rod parameters**.*
             1. **Line and leader characteristics** — mass and diameter
                profiles of the fly line and leader.  {not_yet}
             1. **Casting parameters** — the caster's motion: loaded,
                created or extracted from footage.  {not_yet}
             1. **Simulate a fly cast** — a continuum (FEM) simulation of
                the coupled rod and line, using the rod, line and casting
                parameters from steps 2–4, with optional **air drag**
                (Reynolds law) and **material damping** (Kelvin–Voigt).
                {cast_step}

             The continuum engine behind step 5 is already part of the
             library.

             #### The following is planned but not fully implemented:
             1. A fly subdomain at the line tip so the line can unroll
                into a crisp loop
             1. A full quantitative cast model with tuned parameters, validated against high-speed footage
                (the Cast #1 stroke is still fitted by eye to the tabulated rod)
             1. A design tool to explore the effect of different rod tapers and line profiles

             The full sourcecode is available on GitHub
             [https://github.com/grunde73/flycastsim](https://github.com/grunde73/flycastsim),
             licensed AGPL-3.0-or-later for the code and CC BY-SA 4.0 for
             the data.  And updated documentation is found here:
             [https://grunde73.github.io/flycastsim/](https://grunde73.github.io/flycastsim/).
             
             
             ## Disclaimer
              
             > "Essentially, all models are wrong, but some are useful."
             >
             > George E. P. Box
             
             Remember, models are just models. So be critical and aware
             of the limitations and assumptions of all models, including
             the ones found here :-D
             """)

elif topic[1] == 1:
    # Widget for brick-spring-car model
    st.write("""
    # Simple 1-D casting model
    Simulation using a simple 1-D (toy) model of casting
    (a car pulling a brick using a linear spring).
    
    You can *play with the parameters* to get a feeling for 
    how various line weight, rod stiffness, input, etc.
    affects the cast and line launch speed.
    """)

    if show_intro:
        st.write("""
        ## Brick-spring-car model
        """)
        st.image("./docs/fig/brick_spring.png")
        st.write("""
        The "simplest possible" (limited) model for a fly cast
        (or spin cast) is probably the *brick-spring-car*
        model. 
        
        In this model the line is replaced by a "brick" which
        is pulled along an imaginary frictionless surface
        by an imaginary car connected by a spring.
        The movement of the car mimics rod leverage, and
        the spring mimics the elastic bending and un-bending
        of the rod. 
        
        The model is solved numerically (with tunable
        parameters and driving), and you can play with the
        parameters in the model.  
        
        This can be used to understand and get a feeling for:
        * The relation and interplay of "leverage" and "spring"
        * Understanding the effect of hard and soft stops
        * Understanding the importance of "work path"
         
        This model is of course not super original as it is
        just a simple forced harmonic oscillator model;
        one of the most *used* and *abused* models in physics...
        
        You'll be able to tune and change the input parameters
        in the sidebar. The corresponding results will be
        plotted and animated below.
        
        The full sourcecode is available on GitHub
        [https://github.com/grunde73/flycastsim](https://github.com/grunde73/flycastsim).
        
       
        """)


    # Set up adjustable simulation parameters
    show_simulation = st.sidebar.checkbox("Show animation")
    show_base = st.sidebar.checkbox("Show reference case", value=True)
    mark_events = st.sidebar.checkbox("Mark key events", value=True)
    # Default/baseline parameters
    k_d = 1.0 # 1 N/m

    st.sidebar.write("## Adjust simulation parameters")
    k = st.sidebar.slider("Spring stiffness [N/m]", 0.5, 3.0, k_d, 0.1)
    m_d = 10 # 10g
    m = st.sidebar.slider("Brick mass [g]", 5, 40, m_d, 1)
    m_d /= 1000.0
    m /= 1000.0   # from g to kg
    c_max_speed_d = 18.0 # m/s
    c_max_speed = st.sidebar.slider("Car max speed [m/s]", 3.0, 40.0,
                                    c_max_speed_d, 1.0, format="%0f")

    c_turn_t_d = 0.3 # [s]
    c_turn_t = st.sidebar.slider("Stop acceleration time [s]", 0.05,
                                 1.0, c_turn_t_d, 0.01)
    c_stop_t_d = 0.45 # [s]
    c_stop_t = st.sidebar.slider("Full stop time [s]", 0.05, 1.0,
                                 c_stop_t_d, 0.01)

    if c_stop_t <= c_turn_t:
        st.sidebar.warning("stop time forced to turn time + 0.01s")
        c_stop_t = c_turn_t + 0.01

    d0 = 0
    start_cond = (0, 0)  # [x(t0), v(t0)]
    ts = (2.0, c_turn_t, c_stop_t)  # [sim_tmax, t_break, t_stop]
    vct = (0, c_max_speed, 0)  # [v_car(t0), v_car_max, v_car_end]

    # Default settings
    ts_d = (2.0, c_turn_t_d, c_stop_t_d)
    vct_d = (0, c_max_speed_d, 0)

    # Run with default
    @st.cache_data
    def _cache_default():
        _res = brick_spring_simple(k_d, m_d, d0, start_cond, ts_d, vct_d)
        _res.columns = ["base " + _c for _c in _res.columns]
        return _res
    res_d = _cache_default()

    # Run simulation
    if ts != ts_d or vct_d != vct or k_d != k or m_d != m:
        is_base = False
        res = brick_spring_simple(k, m, d0, start_cond, ts, vct)
    else:
        is_base = True
        res = res_d

    # Capture returned columns and select for plotting
    show_columns = []
    st.sidebar.write("Plot columns:")
    for c in res.columns:
        show_columns.append((c, st.sidebar.checkbox(c)))

    plot_cols = [_c[0] for _c in show_columns if _c[1]]

    st.write("### Simulation results:")

    if len(plot_cols) == 0:
        plot_cols = [_c[0] for _c in show_columns if _c[0].endswith("speed")]

    # grab selected columns in base results
    if not is_base and show_base:
        base_cols = [c for c in res_d for s in plot_cols if c.endswith(s)]
        full_plot_cols = base_cols + plot_cols
        fig = plot_brick_spring(pd.concat([res_d, res], axis=0), full_plot_cols,
                                mark_events=mark_events)
        st.write(f"""
        The results are compared to the base parameters which are selected
        to mimic the *stiffness* of a *5wt rod*, *10m of 5wt* line
        and the a casting stroke used false casting this length of line:
        
        | Baseline           |  Baseline  |
        |---------           |------------|
        | Spring  constant: {k_d:0.1f} [N/m]  | Brick mass: {m_d * 1000.0:0.1f} [g]          | 
        | Car max speed: {c_max_speed_d:0.1f} [m/s]     | Car peak speed time: {c_turn_t_d:0.2f} [s] | 
        | Car stop time: {c_stop_t_d:0.2f} [s]       |                                 | 
        """)
    else:
        fig = plot_brick_spring(res, plot_cols, mark_events=mark_events)
    st.plotly_chart(fig)

    # Animation: rendered client-side with Plotly (smooth, scrubbable)
    if show_simulation:
        st.write("### Animation")
        anim_fig = animate_brick_spring(res)
        st.plotly_chart(anim_fig, width='stretch')


elif topic[1] == 2:
    from cast_pages import cast_page

    cast_page(show_intro)


elif topic[1] == 3:
    # Tab-style view selector: unlike st.tabs, only the selected view runs,
    # so the swingweight sidebar inputs and the upload/fit work stay out of
    # the other views.
    rod_view = st.radio(
        "Rod parameters view",
        ["Swingweight", "Stiffness profiles", "Upload & fit"],
        horizontal=True, label_visibility="collapsed", key="rod_view")
    if rod_view == "Stiffness profiles":
        stiffness_profiles_page(show_intro)
        st.stop()
    if rod_view == "Upload & fit":
        upload_fit_page(show_intro)
        st.stop()

    st.write("""
    # Rod parameters — Swingweight
    Estimate a fly rod's **swingweight**: the moment of inertia (MOI) of the
    rod about an axis at the **butt**.  Swingweight captures how a rod *feels*
    to swing far better than its bare mass — mass out towards the tip counts
    much more than mass near the grip, because MOI grows with the **square** of
    the distance to the axis.

    The estimate uses the method from Løvoll & Angus,
    *Measuring fly rod "swingweight"* (2008) — bundled under
    [`data/swingweight.pdf`](https://www.sexyloops.com/articles/swingweight.pdf).
    It assumes the mass density of each section falls off linearly from the
    thick end, accounts for the **ferrule overlap**, and applies a dedicated
    **reel-seat / grip** correction to the butt section of finished rods.
    """)

    if show_intro:
        st.info("""
        **What you measure (per section, butt → tip):**

        1. the **section length**,
        1. the **section mass**, and
        1. the **balance point** — the distance from the *thick (butt) end* of
           that section to where it balances on a hard edge.

        Also measure the **total assembled length** of the rod (used to work
        out the ferrule overlap).  Use scales with ~0.1 g resolution and
        measure lengths to ~1 mm: the paper notes the swingweight estimate is
        good to about **±1 g·m²**.
        """)

    example_rods = load_example_rods()
    example_identities = {(r.make, r.model) for r in example_rods}
    measured_rods = [
        r for r in load_measured_rods()
        if (r.make, r.model) not in example_identities
    ]
    examples = example_rods + measured_rods
    example_labels = ["— custom (enter your own) —"] + [r.label for r in examples]

    st.sidebar.write("## Rod measurements")
    preset = st.sidebar.selectbox(
        "Start from", example_labels,
        help="Load a worked-example rod from the paper or one of the measured "
             "rods, or enter your own measurements in the table.")
    has_reel_seat = st.sidebar.checkbox(
        "Finished rod (reel seat + grip)", value=True,
        help="Tick for a built rod so the heavy reel seat and grip at the "
             "butt are corrected for. Untick for a bare blank.")

    is_custom = preset == example_labels[0]
    selected_rod = (None if is_custom else
                    examples[example_labels.index(preset) - 1])

    # Number of sections selector — custom data only (presets define their own
    # section count).
    if is_custom:
        n_sections = int(st.sidebar.number_input(
            "Number of sections", min_value=1, max_value=8, value=4, step=1,
            help="How many sections (pieces) your rod has, butt to tip."))
    else:
        n_sections = len(examples[example_labels.index(preset) - 1].sections)

    def _section_label(i, n):
        if i == 0:
            return "butt"
        if i == n - 1:
            return "tip"
        return f"section {i + 1}"

    def _rows_from_example(rod):
        return [
            {"Section": s.name or _section_label(i, len(rod.sections)),
             "Mass [g]": round(s.mass * 1000.0, 2),
             "Length [m]": s.length,
             "Balance point [m]": s.mass_center}
            for i, s in enumerate(rod.sections)
        ]

    # Per-position defaults used to seed / grow the custom table.
    _custom_defaults = [
        {"Mass [g]": 60.0, "Length [m]": 0.72, "Balance point [m]": 0.16},
        {"Mass [g]": 16.0, "Length [m]": 0.72, "Balance point [m]": 0.31},
        {"Mass [g]": 8.0, "Length [m]": 0.72, "Balance point [m]": 0.32},
        {"Mass [g]": 4.0, "Length [m]": 0.72, "Balance point [m]": 0.33},
    ]

    def _custom_rows(n, existing=None):
        """Build exactly ``n`` custom rows, keeping existing values by index."""
        rows = []
        existing = existing if existing is not None else []
        for i in range(n):
            if i < len(existing):
                vals = dict(existing[i])
            elif i < len(_custom_defaults):
                vals = dict(_custom_defaults[i])
            else:
                vals = {"Mass [g]": 3.0, "Length [m]": 0.72,
                        "Balance point [m]": 0.33}
            vals["Section"] = _section_label(i, n)
            rows.append({"Section": vals["Section"],
                         "Mass [g]": vals["Mass [g]"],
                         "Length [m]": vals["Length [m]"],
                         "Balance point [m]": vals["Balance point [m]"]})
        return rows

    # Seed / rebuild the editable table when the preset changes, or (for custom
    # data) when the section count changes — preserving entered values on resize.
    preset_changed = st.session_state.get("sw_preset") != preset
    count_changed = (is_custom
                     and st.session_state.get("sw_n_sections") != n_sections)
    if preset_changed or count_changed:
        st.session_state["sw_preset"] = preset
        st.session_state["sw_n_sections"] = n_sections
        if is_custom:
            prev = st.session_state.get("sw_rows")
            existing = prev.to_dict("records") if prev is not None else None
            st.session_state["sw_rows"] = pd.DataFrame(
                _custom_rows(n_sections, existing))
            if preset_changed:
                st.session_state["sw_assembled"] = 2.73
                st.session_state["sw_reel"] = True
        else:
            st.session_state["sw_rows"] = pd.DataFrame(
                _rows_from_example(selected_rod))
            st.session_state["sw_assembled"] = float(
                selected_rod.assembled_length)
            st.session_state["sw_reel"] = bool(selected_rod.has_reel_seat)

    assembled_length = st.sidebar.number_input(
        "Assembled rod length [m]", min_value=0.5, max_value=6.0,
        value=float(st.session_state.get("sw_assembled", 2.73)), step=0.01,
        format="%.3f",
        help="Length of the fully assembled rod. The sum of the section "
             "lengths above will normally exceed this by the ferrule overlap.")

    st.write("### Section measurements (butt → tip)")
    st.caption("Set the **number of sections** in the sidebar (for custom "
               "data), then fill in each row. *Balance point* is measured from "
               "the thick (butt) end of each section.")
    # Shape-dependent key so the editor remounts when the row count changes,
    # avoiding stale per-cell edit state from a different section count.
    _editor_key = f"sw_editor_{is_custom}_{n_sections}"
    edited = st.data_editor(
        st.session_state["sw_rows"], num_rows="fixed",
        width='stretch', key=_editor_key,
        column_config={
            "Section": st.column_config.TextColumn("Section", disabled=True),
            "Mass [g]": st.column_config.NumberColumn(
                "Mass [g]", min_value=0.0, step=0.1, format="%.2f"),
            "Length [m]": st.column_config.NumberColumn(
                "Length [m]", min_value=0.0, step=0.01, format="%.3f"),
            "Balance point [m]": st.column_config.NumberColumn(
                "Balance point [m]", min_value=0.0, step=0.01, format="%.3f"),
        })
    # Persist the latest values so they survive a section-count resize.
    st.session_state["sw_rows"] = edited.copy()

    # Build RodSection list from the (possibly edited) table.
    rows = edited.dropna(subset=["Mass [g]", "Length [m]", "Balance point [m]"])
    sections = []
    for i, row in rows.reset_index(drop=True).iterrows():
        length = float(row["Length [m]"])
        x_cm = float(row["Balance point [m]"])
        mass_g = float(row["Mass [g]"])
        name = str(row["Section"]) if str(row["Section"]).strip() else \
            f"section {i + 1}"
        if length <= 0 or mass_g <= 0:
            continue
        sections.append(RodSection.from_grams(mass_g, length, x_cm, name=name))

    if len(sections) == 0:
        st.info("Enter at least one rod section above to estimate the "
                "swingweight.")
        st.stop()

    if has_reel_seat and len(sections) < 2:
        st.warning("The reel-seat / grip correction needs at least two "
                   "sections (the butt blank balance point is inferred from "
                   "the section above). Showing the bare-blank estimate "
                   "instead — untick *Finished rod* to silence this notice.")
        use_reel_seat = False
    else:
        use_reel_seat = has_reel_seat

    # The linear-density model is only valid for a section's balance point in
    # [l/3, 2l/3]. Skip the butt section when the reel-seat correction is on:
    # its measured balance point is deliberately distorted by the reel seat
    # and is not used directly (the blank balance point is inferred instead).
    for i, sec in enumerate(sections):
        if use_reel_seat and i == 0:
            continue
        lo, hi = sec.length / 3.0, 2.0 * sec.length / 3.0
        if not (lo - 1e-9 <= sec.mass_center <= hi + 1e-9):
            st.warning(
                f"**{sec.name}**: balance point {sec.mass_center:.3f} m is "
                f"outside the valid range [{lo:.3f}, {hi:.3f}] m (l/3 … 2l/3) "
                f"for the linear-density model — the estimate may be "
                f"unreliable.")

    result = estimate_swingweight(sections, assembled_length,
                                  has_reel_seat=use_reel_seat)

    st.write("### Result")
    if (selected_rod is not None
            and getattr(selected_rod, "reference_swingweight_gm2", None)
            is None):
        st.caption(
            "Calculated estimate; no published swingweight reference is "
            "available for this rod.")
    c1, c2 = st.columns(2)
    c1.metric("Swingweight  Iₛ", f"{result.swingweight_gm2:.1f} g·m²")
    c2.metric("Total rod mass",
              f"{sum(s.mass for s in sections) * 1000.0:.1f} g")
    st.caption("Think of the swingweight as the mass you'd feel if it were "
               "stuck on the tip of an imaginary 1 m long massless stick.")

    st.plotly_chart(plot_swingweight_contributions(result), width='stretch')

    st.write("### Per-section breakdown")
    breakdown = pd.DataFrame([
        {"Section": s.name,
         "Mass [g]": s.mass * 1000.0,
         "Length [m]": s.length,
         "Balance pt [m]": s.mass_center,
         "Dist. to butt d [m]": s.d,
         "MOI [g·m²]": s.I_sec_gm2,
         "Share [%]": (100.0 * s.I_sec / result.swingweight
                       if result.swingweight else 0.0)}
        for s in result.sections
    ])
    st.dataframe(
        breakdown.style.format({
            "Mass [g]": "{:.2f}", "Length [m]": "{:.3f}",
            "Balance pt [m]": "{:.3f}", "Dist. to butt d [m]": "{:.3f}",
            "MOI [g·m²]": "{:.2f}", "Share [%]": "{:.1f}"}),
        width='stretch', hide_index=True)

    if result.n_ferrules > 0:
        st.caption(
            f"Estimated ferrule overlap: **{result.ferrule_overlap * 1000:.1f} "
            f"mm** per ferrule ({result.n_ferrules} ferrules; section lengths "
            f"sum to {result.sum_section_length:.3f} m vs. "
            f"{result.assembled_length:.3f} m assembled).")

    if result.reel_seat_grip is not None:
        rsg = result.reel_seat_grip
        st.caption(
            f"Reel-seat / grip correction: modelled as a {rsg.length * 100:.0f} "
            f"cm uniform cylinder of **{rsg.mass * 1000:.1f} g**, leaving a "
            f"**{rsg.blank_mass * 1000:.1f} g** butt blank with inferred "
            f"balance point {rsg.x_bcm:.3f} m from the butt.")

elif topic[1] == 4:
    from video_pages import video_tracking_page

    video_tracking_page()
