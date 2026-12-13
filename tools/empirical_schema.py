#!/usr/bin/env python3
"""empirical_schema.py — Clean-room, hardware-validated AD102 NV_FUSE schema.

Contains ONLY register offsets, widths, and Chain-1/Chain-2 layouts that are
independently measured and cross-validated against the physical AD102 dumps in
data/cards/ (and public RTX 4090 / RTX 4070 Ti SUPER shadow anchors).

No vendor headers, no vendor-derived fixed-row coordinate tables, and no
unverified register dumps are included.
"""

# ----------------------------------------------------------------------------
# Measured NV_FUSE register definitions (offset -> metadata)
# Every entry below is directly observed and validated on AD102 hardware dumps.
# ----------------------------------------------------------------------------
EMPIRICAL_REGISTERS = [
    # Fuse controller & status (0x820000..0x820088)
    {"name": "NV_FUSE_FUSECTRL", "addr": 0x820000, "width": 32, "kind": "control", "class": "controller"},
    {"name": "NV_FUSE_FUSEADDR", "addr": 0x820004, "width": 10, "kind": "control", "class": "controller-sanitized"},
    {"name": "NV_FUSE_FUSERDATA", "addr": 0x820008, "width": 32, "kind": "control", "class": "controller-sanitized"},
    {"name": "NV_FUSE_EN_SW_OVERRIDE", "addr": 0x820040, "width": 1, "kind": "control", "class": "security"},
    {"name": "NV_FUSE_IFF_RECORD", "addr": 0x820050, "width": 32, "kind": "control", "class": "iff"},
    {"name": "NV_FUSE_DEBUGCTRL", "addr": 0x820060, "width": 32, "kind": "control", "class": "security+debug"},
    {"name": "NV_FUSE_ENABLE_FUSE_PROGRAM_STATUS", "addr": 0x820078, "width": 1, "kind": "status", "class": "security"},
    {"name": "NV_FUSE_DISABLE_SW_OVERRIDE_STATUS", "addr": 0x820084, "width": 1, "kind": "status", "class": "security"},

    # Privilege-Level Masks (PLMs) — measured live on all 4 repo dies
    {"name": "NV_FUSE_TPC_FLOORSWEEP_PRIV_LEVEL_MASK", "addr": 0x8200D0, "width": 32, "kind": "plm", "class": "plm+floorsweep"},
    {"name": "NV_FUSE_KAPPAINFO_PRIV_LEVEL_MASK", "addr": 0x8200D4, "width": 32, "kind": "plm", "class": "plm+read-restricted"},
    {"name": "NV_FUSE_RECONFIG_PRIV_LEVEL_MASK", "addr": 0x8200D8, "width": 32, "kind": "plm", "class": "plm+floorsweep"},
    {"name": "NV_FUSE_FLOORSWEEP_PRIV_LEVEL_MASK", "addr": 0x8200DC, "width": 32, "kind": "plm", "class": "plm+floorsweep"},
    {"name": "NV_FUSE_DEBUGCTRL_PRIV_LEVEL_MASK", "addr": 0x8200E0, "width": 32, "kind": "plm", "class": "plm+debug"},
    {"name": "NV_FUSE_FUSETIME_PRIV_LEVEL_MASK", "addr": 0x8200E4, "width": 32, "kind": "plm", "class": "plm+controller"},
    {"name": "NV_FUSE_SRAM_VMIN_PRIV_LEVEL_MASK", "addr": 0x8200E8, "width": 32, "kind": "plm", "class": "plm+read-restricted"},
    {"name": "NV_FUSE_SPEEDOINFO_PRIV_LEVEL_MASK", "addr": 0x8200EC, "width": 32, "kind": "plm", "class": "plm+read-restricted"},
    {"name": "NV_FUSE_IDDQINFO_PRIV_LEVEL_MASK", "addr": 0x8200F0, "width": 32, "kind": "plm", "class": "plm+read-restricted"},
    {"name": "NV_FUSE_WDATA_PRIV_LEVEL_MASK", "addr": 0x8200F4, "width": 32, "kind": "plm", "class": "plm+controller"},
    {"name": "NV_FUSE_FUSECTRL_PRIV_LEVEL_MASK", "addr": 0x8200F8, "width": 32, "kind": "plm", "class": "plm+controller"},
    {"name": "NV_FUSE_OPT_PRIV_LEVEL_MASK", "addr": 0x8200FC, "width": 32, "kind": "plm", "class": "plm+opt"},
    {"name": "NV_FUSE_FEATURE_OVERRIDE_ECC_PRIV_LEVEL_MASK", "addr": 0x823800, "width": 32, "kind": "plm", "class": "plm+feature-override"},
    {"name": "NV_FUSE_FEATURE_OVERRIDE_REMAPPER_PRIV_LEVEL_MASK", "addr": 0x823B00, "width": 32, "kind": "plm", "class": "plm+feature-override"},
    {"name": "NV_FUSE_KFUSE_PRIV_LEVEL_MASK", "addr": 0x823B08, "width": 32, "kind": "plm", "class": "plm+kfuse"},
    {"name": "NV_FUSE_FEATURE_OVERRIDE_RAM_ASSIST_PRIV_LEVEL_MASK", "addr": 0x823B20, "width": 32, "kind": "plm", "class": "plm+feature-override"},
    {"name": "NV_FUSE_RAM_SVOP_SYS_PRIV_LEVEL_MASK", "addr": 0x823B24, "width": 32, "kind": "plm", "class": "plm+locked"},

    # Identity, wafer provenance & SKU/feature flags
    {"name": "NV_FUSE_OPT_MCHIP_EN", "addr": 0x820204, "width": 1, "kind": "fixed", "class": "feature"},
    {"name": "NV_FUSE_OPT_ECC_EN", "addr": 0x820228, "width": 1, "kind": "fixed", "class": "feature"},
    {"name": "NV_FUSE_OPT_VENDOR_CODE", "addr": 0x82025C, "width": 4, "kind": "fixed", "class": "identity"},
    {"name": "NV_FUSE_OPT_FAB_CODE", "addr": 0x820260, "width": 6, "kind": "fixed", "class": "identity"},
    {"name": "NV_FUSE_OPT_LOT_CODE_0", "addr": 0x820264, "width": 32, "kind": "fixed", "class": "identity"},
    {"name": "NV_FUSE_OPT_LOT_CODE_1", "addr": 0x820268, "width": 28, "kind": "fixed", "class": "identity"},
    {"name": "NV_FUSE_OPT_WAFER_ID", "addr": 0x82026C, "width": 6, "kind": "fixed", "class": "identity"},
    {"name": "NV_FUSE_OPT_X_COORDINATE", "addr": 0x820270, "width": 9, "kind": "fixed", "class": "identity"},
    {"name": "NV_FUSE_OPT_Y_COORDINATE", "addr": 0x820274, "width": 9, "kind": "fixed", "class": "identity"},
    {"name": "NV_FUSE_OPT_SW_SMC_DISABLE", "addr": 0x82029C, "width": 1, "kind": "fixed", "class": "feature"},
    {"name": "NV_FUSE_OPT_SUBREVISION", "addr": 0x82033C, "width": 4, "kind": "fixed", "class": "identity"},
    {"name": "NV_FUSE_OPT_PDI_0", "addr": 0x820344, "width": 32, "kind": "fixed", "class": "identity"},
    {"name": "NV_FUSE_OPT_PDI_1", "addr": 0x820348, "width": 32, "kind": "fixed", "class": "identity"},
    {"name": "NV_FUSE_OPT_PRIV_SEC_EN", "addr": 0x820434, "width": 1, "kind": "fixed", "class": "security"},
    {"name": "NV_FUSE_OPT_SECURE_FUSE_WDATA_WR_SECURE", "addr": 0x82048C, "width": 1, "kind": "fixed", "class": "security"},
    {"name": "NV_FUSE_OPT_PCIE_DEVIDA", "addr": 0x8204D8, "width": 16, "kind": "chain2", "class": "identity"},
    {"name": "NV_FUSE_OPT_PCIE_DEVIDB", "addr": 0x82056C, "width": 16, "kind": "chain2", "class": "identity"},
    {"name": "NV_FUSE_OPT_DEVID_SW_OVERRIDE_DIS", "addr": 0x820584, "width": 1, "kind": "fixed", "class": "security"},
    {"name": "NV_FUSE_OPT_SECURE_FUSE_FLOORSWEEP_WR_SECURE", "addr": 0x820598, "width": 1, "kind": "fixed", "class": "security"},
    {"name": "NV_FUSE_OPT_FUSE_FILE_VERSION", "addr": 0x82105C, "width": 8, "kind": "chain2", "class": "identity"},
    {"name": "NV_FUSE_OPT_SKU_ID", "addr": 0x821060, "width": 8, "kind": "chain2", "class": "identity"},
    {"name": "NV_FUSE_OPT_PRODUCTION_MODE", "addr": 0x8218FC, "width": 1, "kind": "fixed", "class": "security"},

    # Chain 1 — Floorsweep & TPC Reconfig registers (100% validated)
    {"name": "NV_FUSE_OPT_LTC_DISABLE", "addr": 0x8202C4, "width": 12, "kind": "chain1", "class": "floorsweep"},
    {"name": "NV_FUSE_OPT_GPC_DISABLE", "addr": 0x820350, "width": 12, "kind": "chain1", "class": "floorsweep"},
    {"name": "NV_FUSE_OPT_FBP_DISABLE", "addr": 0x820364, "width": 6, "kind": "chain1", "class": "floorsweep"},
    {"name": "NV_FUSE_OPT_FBIO_DISABLE", "addr": 0x82036C, "width": 6, "kind": "chain1", "class": "floorsweep"},
    {"name": "NV_FUSE_OPT_NVJPG_DISABLE", "addr": 0x820370, "width": 4, "kind": "chain1", "class": "floorsweep"},
    {"name": "NV_FUSE_OPT_NVDEC_DISABLE", "addr": 0x820378, "width": 4, "kind": "chain1", "class": "floorsweep"},
    {"name": "NV_FUSE_OPT_SPARE_FS", "addr": 0x820398, "width": 32, "kind": "chain1", "class": "floorsweep"},
    {"name": "NV_FUSE_OPT_NVENC_DISABLE", "addr": 0x820414, "width": 3, "kind": "chain1", "class": "floorsweep"},
    {"name": "NV_FUSE_OPT_ROP_DISABLE", "addr": 0x821108, "width": 24, "kind": "chain1", "class": "floorsweep"},
    {"name": "NV_FUSE_OPT_FS_DUMMY_DISABLE", "addr": 0x8230F8, "width": 1, "kind": "chain1", "class": "floorsweep"},
]

# Per-GPC TPC disable (GPC 0..9 contiguous at 0x820760..0x820784; GPC 10..11 at 0x820BA0/BA4)
TPC_DISABLE_ADDRS = [0x820760 + 4 * g for g in range(10)] + [0x820BA0, 0x820BA4]
for _g, _a in enumerate(TPC_DISABLE_ADDRS):
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_OPT_TPC_GPC{_g}_DISABLE", "addr": _a, "width": 6,
        "kind": "chain1", "class": "floorsweep",
    })

# Per-GPC TPC reconfig
TPC_RECONFIG_ADDRS = (
    [0x820788 + 4 * g for g in range(6)]
    + [0x820B94, 0x821218, 0x82121C, 0x821238, 0x82123C, 0x82125C]
)
for _g, _a in enumerate(TPC_RECONFIG_ADDRS):
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_OPT_TPC_GPC{_g}_RECONFIG", "addr": _a, "width": 6,
        "kind": "chain1", "class": "floorsweep+reconfig",
    })

# Per-GPC PES disable & status
for _g in range(12):
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_OPT_PES_GPC{_g}_DISABLE", "addr": 0x822200 + 4 * _g, "width": 3,
        "kind": "chain1", "class": "floorsweep",
    })
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_STATUS_OPT_PES_GPC{_g}", "addr": 0x820DBC + 4 * _g, "width": 3,
        "kind": "status", "class": "status+floorsweep",
    })

# Per-FBP L2 slice disable / CP / defective / status
for _f in range(6):
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_OPT_L2SLICE_FBP{_f}_DISABLE", "addr": 0x821200 + 4 * _f, "width": 8,
        "kind": "chain1", "class": "floorsweep",
    })
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_OPT_L2SLICE_FBP{_f}_DISABLE_CP", "addr": 0x821220 + 4 * _f, "width": 8,
        "kind": "chain2", "class": "chip-probe",
    })
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_OPT_L2SLICE_FBP{_f}_DEFECTIVE", "addr": 0x821240 + 4 * _f, "width": 8,
        "kind": "fixed", "class": "defect",
    })
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_STATUS_OPT_L2SLICE_FBP{_f}", "addr": 0x822900 + 4 * _f, "width": 8,
        "kind": "status", "class": "status+floorsweep",
    })
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_STATUS_OPT_LTC_FBP{_f}", "addr": 0x820D70 + 4 * _f, "width": 2,
        "kind": "status", "class": "status+floorsweep",
    })

# Effective STATUS_OPT_* & CTRL_OPT_* registers
EMPIRICAL_REGISTERS.extend([
    {"name": "NV_FUSE_STATUS_OPT_NVJPG", "addr": 0x820C0C, "width": 4, "kind": "status", "class": "status+floorsweep"},
    {"name": "NV_FUSE_STATUS_OPT_FBIO", "addr": 0x820C14, "width": 6, "kind": "status", "class": "status+floorsweep"},
    {"name": "NV_FUSE_STATUS_OPT_GPC", "addr": 0x820C1C, "width": 12, "kind": "status", "class": "status+floorsweep"},
    {"name": "NV_FUSE_STATUS_OPT_NVDEC", "addr": 0x820C24, "width": 4, "kind": "status", "class": "status+floorsweep"},
    {"name": "NV_FUSE_STATUS_OPT_SPARE_FS", "addr": 0x820C30, "width": 32, "kind": "status", "class": "status+floorsweep"},
    {"name": "NV_FUSE_STATUS_OPT_FBP", "addr": 0x820D38, "width": 6, "kind": "status", "class": "status+floorsweep"},
    {"name": "NV_FUSE_STATUS_OPT_NVENC", "addr": 0x820D68, "width": 3, "kind": "status", "class": "status+floorsweep"},
    {"name": "NV_FUSE_STATUS_OPT_NVLINK", "addr": 0x820DB8, "width": 1, "kind": "status", "class": "status+floorsweep"},
    {"name": "NV_FUSE_STATUS_OPT_OFA", "addr": 0x820E34, "width": 1, "kind": "status", "class": "status+floorsweep"},
])
for _g in range(12):
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_STATUS_OPT_TPC_GPC{_g}", "addr": 0x820C38 + 4 * _g, "width": 6,
        "kind": "status", "class": "status+floorsweep",
    })
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_STATUS_OPT_ROP_GPC{_g}", "addr": 0x822880 + 4 * _g, "width": 2,
        "kind": "status", "class": "status+floorsweep",
    })

# Whole-unit & per-GPC DEFECTIVE (fixed rows) and DISABLE_CP (Chain 2)
EMPIRICAL_REGISTERS.extend([
    {"name": "NV_FUSE_OPT_GPC_DEFECTIVE", "addr": 0x8205C4, "width": 12, "kind": "fixed", "class": "defect"},
    {"name": "NV_FUSE_OPT_FBP_DEFECTIVE", "addr": 0x8205CC, "width": 6, "kind": "fixed", "class": "defect"},
    {"name": "NV_FUSE_OPT_FBIO_DEFECTIVE", "addr": 0x8205D4, "width": 6, "kind": "fixed", "class": "defect"},
    {"name": "NV_FUSE_OPT_NVENC_DEFECTIVE", "addr": 0x8205DC, "width": 3, "kind": "fixed", "class": "defect"},
    {"name": "NV_FUSE_OPT_LTC_DEFECTIVE", "addr": 0x8205E8, "width": 12, "kind": "fixed", "class": "defect"},
    {"name": "NV_FUSE_OPT_ROP_DEFECTIVE", "addr": 0x821114, "width": 24, "kind": "fixed", "class": "defect"},
    {"name": "NV_FUSE_OPT_GPC_DISABLE_CP", "addr": 0x82022C, "width": 12, "kind": "chain2", "class": "chip-probe"},
    {"name": "NV_FUSE_OPT_FBP_DISABLE_CP", "addr": 0x820234, "width": 6, "kind": "chain2", "class": "chip-probe"},
    {"name": "NV_FUSE_OPT_LTC_DISABLE_CP", "addr": 0x8202E4, "width": 12, "kind": "chain2", "class": "chip-probe"},
    {"name": "NV_FUSE_OPT_NVENC_DISABLE_CP", "addr": 0x82045C, "width": 3, "kind": "chain2", "class": "chip-probe"},
    {"name": "NV_FUSE_OPT_FBIO_DISABLE_CP", "addr": 0x820460, "width": 6, "kind": "chain2", "class": "chip-probe"},
    {"name": "NV_FUSE_OPT_ROP_DISABLE_CP", "addr": 0x821110, "width": 24, "kind": "chain2", "class": "chip-probe"},
    {"name": "NV_FUSE_OPT_FS_DUMMY_DISABLE_CP", "addr": 0x8230FC, "width": 1, "kind": "chain2", "class": "chip-probe"},
])

TPC_DEFECTIVE_ADDRS = [
    0x8205C8, 0x820508, 0x82050C, 0x820514, 0x820564, 0x8205AC, 0x820B84,
    0x8210A0, 0x8210A4, 0x8210A8, 0x8210AC, 0x8210B0,
]
TPC_DISABLE_CP_ADDRS = [
    0x820230, 0x820504, 0x8205F4, 0x8205A0, 0x8204C4, 0x8204CC, 0x820B8C,
    0x821260, 0x821264, 0x821268, 0x82126C, 0x821270,
]
PES_DEFECTIVE_ADDRS = [
    0x8210B4, 0x8210B8, 0x8210BC, 0x8210C4, 0x8210C8, 0x8210CC,
    0x8210D0, 0x8210D4, 0x8210D8, 0x8210DC, 0x8210F4, 0x8210F8,
]
PES_DISABLE_CP_ADDRS = [0x821274 + 4 * g for g in range(12)]

for _g in range(12):
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_OPT_TPC_GPC{_g}_DEFECTIVE", "addr": TPC_DEFECTIVE_ADDRS[_g],
        "width": 6, "kind": "fixed", "class": "defect",
    })
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_OPT_TPC_GPC{_g}_DISABLE_CP", "addr": TPC_DISABLE_CP_ADDRS[_g],
        "width": 6, "kind": "chain2", "class": "chip-probe",
    })
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_OPT_PES_GPC{_g}_DEFECTIVE", "addr": PES_DEFECTIVE_ADDRS[_g],
        "width": 3, "kind": "fixed", "class": "defect",
    })
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_OPT_PES_GPC{_g}_DISABLE_CP", "addr": PES_DISABLE_CP_ADDRS[_g],
        "width": 3, "kind": "chain2", "class": "chip-probe",
    })

# Empirically anchored Chain 2 calibration / trim / identity registers
EMPIRICAL_REGISTERS.extend([
    {"name": "NV_FUSE_OPT_SCI_BG_VOLTAGE", "addr": 0x820108, "width": 8, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_CP2_TDIODE_OFFSET", "addr": 0x820120, "width": 8, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_INT_TS_A", "addr": 0x820280, "width": 10, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_INT_TS_B", "addr": 0x820284, "width": 10, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CALIBRATE", "addr": 0x820288, "width": 8, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_UPHY_PLL_BANDGAP_TRIM_NVHS_0", "addr": 0x820300, "width": 3, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_UPHY_PLL_BANDGAP_TRIM_NVHS_1", "addr": 0x820304, "width": 3, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_UPHY_PLL_BANDGAP_TRIM_NVHS_2", "addr": 0x820308, "width": 3, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_UPHY_PLL_BANDGAP_TRIM_PCIE", "addr": 0x82030C, "width": 3, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_SPEEDO_REV", "addr": 0x8204A0, "width": 3, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_FT_REV", "addr": 0x8204B4, "width": 11, "kind": "chain2", "class": "identity"},
    {"name": "NV_FUSE_OPT_CP_REV", "addr": 0x8204B8, "width": 11, "kind": "chain2", "class": "identity"},
    {"name": "NV_FUSE_OPT_CP1_TDIODE_OFFSET", "addr": 0x8204C8, "width": 8, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_PCIE_MAGIC_BITS_C", "addr": 0x82051C, "width": 32, "kind": "chain2", "class": "pcie"},
    {"name": "NV_FUSE_OPT_PCIE_MAGIC_BITS_D", "addr": 0x820520, "width": 32, "kind": "chain2", "class": "pcie"},
    {"name": "NV_FUSE_OPT_SCI_TEMP_COEFF_ADJ_A", "addr": 0x8206D4, "width": 10, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_SCI_TEMP_COEFF_ADJ_B", "addr": 0x8206D8, "width": 10, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CAL_AVG", "addr": 0x821008, "width": 8, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CAL_OFFSET_0", "addr": 0x82100C, "width": 5, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CAL_OFFSET_1", "addr": 0x821010, "width": 5, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CAL_OFFSET_2", "addr": 0x821014, "width": 5, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CAL_OFFSET_3", "addr": 0x821018, "width": 5, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CAL_OFFSET_4", "addr": 0x82101C, "width": 5, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CAL_OFFSET_5", "addr": 0x821020, "width": 5, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CAL_OFFSET_6", "addr": 0x821024, "width": 5, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CAL_OFFSET_7", "addr": 0x821028, "width": 5, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CAL_OFFSET_8", "addr": 0x821098, "width": 5, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CAL_OFFSET_9", "addr": 0x82109C, "width": 5, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CAL_OFFSET_10", "addr": 0x82110C, "width": 5, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_TS_CAL_OFFSET_11", "addr": 0x821258, "width": 5, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_FBA_PADS_TRIM", "addr": 0x8211E8, "width": 15, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_FBB_PADS_TRIM", "addr": 0x8211EC, "width": 15, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_FBC_PADS_TRIM", "addr": 0x8211F0, "width": 15, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_FBD_PADS_TRIM", "addr": 0x8211F4, "width": 15, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_FBE_PADS_TRIM", "addr": 0x8211F8, "width": 15, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_FBF_PADS_TRIM", "addr": 0x8211FC, "width": 15, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_ADC_CAL_SHARED", "addr": 0x82130C, "width": 18, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_ADC_CAL_SENSE", "addr": 0x8213E8, "width": 27, "kind": "chain2", "class": "cal-trim"},
    {"name": "NV_FUSE_OPT_ISINK_ADC_CAL", "addr": 0x8215A0, "width": 18, "kind": "chain2", "class": "cal-trim"},
])
for _g in range(12):
    EMPIRICAL_REGISTERS.append({
        "name": f"NV_FUSE_OPT_ADC_CAL_GPC{_g}", "addr": 0x821310 + 4 * _g, "width": 18,
        "kind": "chain2", "class": "cal-trim",
    })

REG_BY_NAME = {r["name"]: r for r in EMPIRICAL_REGISTERS}
REG_BY_ADDR = {r["addr"]: r for r in EMPIRICAL_REGISTERS}

# ----------------------------------------------------------------------------
# Chain 1 (Floorsweep) empirically verified bit layout (bits 74..426)
# Note: 74..79 and 275..280 are value-tied (FBP_DISABLE == FBIO_DISABLE on all
# observed dies); Burst-1 / Chain-2 ordering favors 74..79=FBIO, 275..280=FBP
# (tracked in GitHub Issue #8).
# ----------------------------------------------------------------------------
CHAIN1_LAYOUT = [
    {"name": "FBIO_DISABLE", "lo": 74, "hi": 79, "note": "value-tied with FBP_DISABLE (275..280); Issue #8"},
    {"name": "GPC_DISABLE", "lo": 80, "hi": 91, "note": ""},
    {"name": "NVDEC_DISABLE", "lo": 92, "hi": 95, "note": ""},
    {"name": "NVENC_DISABLE", "lo": 96, "hi": 98, "note": ""},
    {"name": "NVJPG_DISABLE", "lo": 99, "hi": 102, "note": ""},
    {"name": "SPARE_FS", "lo": 107, "hi": 138, "note": ""},
    {"name": "TPC_GPC0..11_DISABLE", "lo": 143, "hi": 214, "note": ""},
    {"name": "PES_GPC0..11_DISABLE", "lo": 215, "hi": 250, "note": ""},
    {"name": "ROP_DISABLE", "lo": 251, "hi": 274, "note": ""},
    {"name": "FBP_DISABLE", "lo": 275, "hi": 280, "note": "value-tied with FBIO_DISABLE (74..79); Issue #8"},
    {"name": "LTC_DISABLE", "lo": 281, "hi": 292, "note": ""},
    {"name": "L2SLICE_FBP0..5_DISABLE", "lo": 293, "hi": 340, "note": ""},
    {"name": "TPC_GPC0..11_RECONFIG", "lo": 354, "hi": 425, "note": "GPC4=378, GPC8=402; GPC7=396 (Issue #7)"},
    {"name": "FS_DUMMY_DISABLE", "lo": 426, "hi": 426, "note": ""},
]

# Empirical contiguous even/odd PRI==RED parity region in fixed rows (0..105 = 53 pairs)
EMPIRICAL_PARITY_PAIRS = 53  # rows 0..105 (even == odd on all observed AD102 dies)
FUSELESS_ROW_LO = 0x144
FUSELESS_ROW_HI = 0x2E3
IFF_ROW_LO = 0x2E3
IFF_ROW_HI = 0x340
KFUSE_ROW_LO = 0x340
KFUSE_ROW_HI = 0x3FF

CHAIN1_SCALAR_ADDRS = {
    "GPC_DISABLE": 0x820350,
    "FBP_DISABLE": 0x820364,
    "FBIO_DISABLE": 0x82036C,
    "LTC_DISABLE": 0x8202C4,
    "ROP_DISABLE": 0x821108,
    "NVDEC_DISABLE": 0x820378,
    "NVENC_DISABLE": 0x820414,
    "NVJPG_DISABLE": 0x820370,
    "SPARE_FS": 0x820398,
    "FS_DUMMY_DISABLE": 0x8230F8,
}


def win_reg(win: dict, addr: int):
    """Read a non-BADF register from a BAR0 shadow dict, or None if blocked/missing."""
    v = win.get(addr)
    if v is None or (v >> 16) == 0xBADF:
        return None
    return v


def decode_fuseless(rows: dict, chain_id: int):
    """Decode a fuseless bitstream (rows 0x144..0x2E2) for one chain ID."""
    blocks = {}
    for r in range(FUSELESS_ROW_LO, FUSELESS_ROW_HI):
        w = rows.get(r, 0)
        if w in (0, 0xFFFFFFFF):
            continue
        if (w >> 5) & 1:
            break
        cid = (((w >> 30) & 0x3) << 5) | (w & 0x1F)
        if cid in (0, 0x7F) or cid != chain_id:
            continue
        blocks[(w >> 6) & 0x1FFF] = (w >> 19) & 0x7FF
    if not blocks:
        return [], {}
    n = (max(blocks) + 1) * 11
    bits = [0] * n
    for b, d in blocks.items():
        for i in range(11):
            bits[b * 11 + i] = (d >> i) & 1
    return bits, blocks


def pdi_from_rows(rows: dict):
    """Reconstruct 64-bit PDI empirically observed at rows 172..174."""
    if not all(r in rows for r in (172, 173, 174)):
        return None
    p0 = ((rows[172] >> 1) & 0x7FFFFFFF) | ((rows[173] & 1) << 31)
    p1 = ((rows[173] >> 1) & 0x7FFFFFFF) | ((rows[174] & 1) << 31)
    return f"{p1:08x}{p0:08x}"


def chain1_decode(rows: dict):
    """Decode all 14 Chain-1 fields from raw fuseless rows."""
    bits, _ = decode_fuseless(rows, 1)
    if len(bits) < 427:
        bits = bits + [0] * (427 - len(bits))
    out = {}
    mapped = set()
    for e in CHAIN1_LAYOUT:
        lo, hi = e["lo"], e["hi"]
        out[e["name"]] = sum(bits[lo + i] << i for i in range(hi - lo + 1))
        mapped.update(range(lo, hi + 1))
    out["_bits"] = bits
    out["_ones"] = sum(bits)
    out["_set_unknown"] = [i for i, b in enumerate(bits) if b and i not in mapped]
    return out


def chain1_live(win: dict):
    """Assemble all 14 Chain-1 fields from live BAR0 shadow registers."""
    out = {k: (win_reg(win, a) or 0) for k, a in CHAIN1_SCALAR_ADDRS.items()}
    tpc = 0
    for g, a in enumerate(TPC_DISABLE_ADDRS):
        tpc |= ((win_reg(win, a) or 0) & 0x3F) << (6 * g)
    out["TPC_GPC0..11_DISABLE"] = tpc
    pes = 0
    for g in range(12):
        pes |= ((win_reg(win, 0x822200 + 4 * g) or 0) & 0x7) << (3 * g)
    out["PES_GPC0..11_DISABLE"] = pes
    l2 = 0
    for f in range(6):
        l2 |= ((win_reg(win, 0x821200 + 4 * f) or 0) & 0xFF) << (8 * f)
    out["L2SLICE_FBP0..5_DISABLE"] = l2
    rec = 0
    for g, a in enumerate(TPC_RECONFIG_ADDRS):
        rec |= ((win_reg(win, a) or 0) & 0x3F) << (6 * g)
    out["TPC_GPC0..11_RECONFIG"] = rec
    return out


def decode_plm(val: int) -> str:
    """Accurately decode a 32-bit NVIDIA Privilege-Level Mask (PLM) register.

    Bits  3:0  = READ_PROTECTION  (1 bit per level L0..L3; 1 = read enabled)
    Bits  7:4  = WRITE_PROTECTION (1 bit per level L0..L3; 1 = write enabled)
    Bits 27:8  = SOURCE_ENABLE    (20-bit PRI source mask; 0xFFFFF = all sources)
    """
    r = val & 0xF
    w = (val >> 4) & 0xF
    src = (val >> 8) & 0xFFFFF

    def lvls(m):
        if m == 0xF:
            return "L0-L3"
        if m == 0:
            return "none"
        return "+".join(f"L{i}" for i in range(4) if (m >> i) & 1)

    src_s = "all-sources" if src == 0xFFFFF else f"src=0x{src:05X}"
    return f"R:{lvls(r)} / W:{lvls(w)} / {src_s}"
