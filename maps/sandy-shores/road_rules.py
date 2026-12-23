"""road_rules.py: which of GTA V's see-through pictures stay on the ground. GTA VI's material here has no soft transparency: what GTA V blends in would be dithered."""
import re
# all of it goes: sand, earth, mud, patches of other asphalt, stains, broken kerbs. Checked by eye with decal_sheet.py
SAND = re.compile(r'cs_rsn_sl_(road_0006|townroad_|agrtarmactrack|tarmactrack|freeway1_0007|lushsoil)|cs_rs[ln]_(aa|hp)_dirtedge|cs_tyretraks|tcs_wetmud|cs_rsl_ps_newtarmac'
    r'|im_ground_(dirt|overlay|cracks)|c?mk_ground_overlay|im_road_(damage|0\d\d)|dc_road_damage|dc_gravel_road|im_roadblends|im_roadmarkings05|dc_parking_(splats|tarmac|blends)|scrn_dtlsroadmarks'
    r'|et_(tarmacbusted|alley|oilstain|tyreskid)|rsn_(et_pudd|am_ground_|am_road_stain|os_crackedtarmac)|cs_rsn_mw_freeway_smashed|cs1_11_rsl_dr_puddle|cs1_02_crack_water|im_waterdamage|im_road_edge|v_mp_oila|cs_rnad_dirtroad|cs_rsn_sm_dirtroad|dch_patch')
# road edges, painted lines and cracks: only the dithered steps go
CRACK = re.compile(r'cs_rsn_sl_(road_000|road[bc]_|freeway)|cs_rsl_ed_|im_roadmarkings|im_ggroadmarkings|dc_roadmarkings|im_concrete_cracks|ap_concrete_cracks|im_road_crossing|im_drains|rsn_dc_plazadrains')
# on the road models these go too; on the land beside them they stay
BESIDE = re.compile(r'im_desertgrnd|cs_rsn_sl_(des|lakeshore|bchsand|coastal|agr)|cs_rsl_aa_|og_gav|sc1_rsn_ns_ground|dh_ch02')
ROAD_MODEL = re.compile(r'road|_rd_|_rd\d|junction|freeway|fwy|hwy')
FLAG = re.compile(r'^prop_flag_(us|sheriff|lsfd|sa|ls|lsservices)(_s|_r)?$')   # stiff here: GTA VI's own cloth flags take their place (gen_map.py)
