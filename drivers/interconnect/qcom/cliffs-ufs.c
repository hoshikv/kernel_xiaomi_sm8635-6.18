// SPDX-License-Identifier: GPL-2.0-only
/*
 * Minimal Cliffs interconnect topology required by the UFS controller.
 *
 * The complete downstream Cliffs NoC driver contains display, camera, PCIe,
 * and modem fabrics. The first-stage UFS path needs both the data path
 * (ufs-ddr: MASTER_UFS_MEM -> SLAVE_EBI1) and the configuration path
 * (cpu-ufs: MASTER_APPSS_PROC -> SLAVE_UFS_MEM_CFG).
 */

#include <dt-bindings/interconnect/qcom,cliffs.h>
#include <linux/bits.h>
#include <linux/interconnect-provider.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/platform_device.h>

#include "icc-rpmh.h"

/* ufs-ddr path: aggre1_noc -> system_noc -> gem_noc -> mc_virt */
static struct qcom_icc_node xm_ufs_mem = {
	.name = "xm_ufs_mem",
	.id = MASTER_UFS_MEM,
	.channels = 1,
	.buswidth = 16,
	.num_links = 1,
	.links = { SLAVE_A1NOC_SNOC },
};

static struct qcom_icc_node qns_a1noc_snoc = {
	.name = "qns_a1noc_snoc",
	.id = SLAVE_A1NOC_SNOC,
	.channels = 1,
	.buswidth = 16,
	.num_links = 1,
	.links = { MASTER_A1NOC_SNOC },
};

static struct qcom_icc_node qnm_aggre1_noc = {
	.name = "qnm_aggre1_noc",
	.id = MASTER_A1NOC_SNOC,
	.channels = 1,
	.buswidth = 16,
	.num_links = 1,
	.links = { SLAVE_SNOC_GEM_NOC_SF },
};

static struct qcom_icc_node qns_gemnoc_sf = {
	.name = "qns_gemnoc_sf",
	.id = SLAVE_SNOC_GEM_NOC_SF,
	.channels = 1,
	.buswidth = 16,
	.num_links = 1,
	.links = { MASTER_SNOC_SF_MEM_NOC },
};

static struct qcom_icc_node qnm_snoc_sf = {
	.name = "qnm_snoc_sf",
	.id = MASTER_SNOC_SF_MEM_NOC,
	.channels = 1,
	.buswidth = 16,
	.num_links = 1,
	.links = { SLAVE_LLCC },
};

static struct qcom_icc_node qns_llcc = {
	.name = "qns_llcc",
	.id = SLAVE_LLCC,
	.channels = 4,
	.buswidth = 16,
	.num_links = 1,
	.links = { MASTER_LLCC },
};

static struct qcom_icc_node llcc_mc = {
	.name = "llcc_mc",
	.id = MASTER_LLCC,
	.channels = 4,
	.buswidth = 4,
	.num_links = 1,
	.links = { SLAVE_EBI1 },
};

static struct qcom_icc_node ebi = {
	.name = "ebi",
	.id = SLAVE_EBI1,
	.channels = 4,
	.buswidth = 4,
};

/* cpu-ufs path: gem_noc -> cnoc_main -> cnoc_cfg */
static struct qcom_icc_node alm_gpu_tcu_apss = {
	.name = "chm_apps",
	.id = MASTER_APPSS_PROC,
	.channels = 3,
	.buswidth = 32,
	.num_links = 1,
	.links = { SLAVE_GEM_NOC_CNOC },
};

static struct qcom_icc_node qns_gem_noc_cnoc = {
	.name = "qns_gem_noc_cnoc",
	.id = SLAVE_GEM_NOC_CNOC,
	.channels = 1,
	.buswidth = 16,
	.num_links = 1,
	.links = { MASTER_GEM_NOC_CNOC },
};

static struct qcom_icc_node qnm_gemnoc_cnoc = {
	.name = "qnm_gemnoc_cnoc",
	.id = MASTER_GEM_NOC_CNOC,
	.channels = 1,
	.buswidth = 16,
	.num_links = 1,
	.links = { SLAVE_CNOC_CFG },
};

static struct qcom_icc_node qns_cnoc_cfg = {
	.name = "qns_cnoc_cfg",
	.id = SLAVE_CNOC_CFG,
	.channels = 1,
	.buswidth = 4,
	.num_links = 1,
	.links = { MASTER_CNOC_CFG },
};

static struct qcom_icc_node qsm_cfg = {
	.name = "qsm_cfg",
	.id = MASTER_CNOC_CFG,
	.channels = 1,
	.buswidth = 4,
	.num_links = 1,
	.links = { SLAVE_UFS_MEM_CFG },
};

static struct qcom_icc_node qhs_ufs_mem_cfg = {
	.name = "qhs_ufs_mem_cfg",
	.id = SLAVE_UFS_MEM_CFG,
	.channels = 1,
	.buswidth = 4,
};

static struct qcom_icc_bcm bcm_mc0 = {
	.name = "MC0",
	.keepalive = true,
	.num_nodes = 1,
	.nodes = { &ebi },
};

static struct qcom_icc_bcm bcm_sh0 = {
	.name = "SH0",
	.keepalive = true,
	.num_nodes = 1,
	.nodes = { &qns_llcc },
};

static struct qcom_icc_bcm bcm_cn0 = {
	.name = "CN0",
	.enable_mask = BIT(0),
	.keepalive = true,
	.num_nodes = 2,
	.nodes = { &qsm_cfg, &qhs_ufs_mem_cfg },
};

static struct qcom_icc_bcm * const gem_noc_bcms[] = {
	&bcm_sh0,
};

static struct qcom_icc_bcm * const mc_virt_bcms[] = {
	&bcm_mc0,
};

static struct qcom_icc_bcm * const cnoc_cfg_bcms[] = {
	&bcm_cn0,
};

static struct qcom_icc_node * const aggre1_noc_nodes[] = {
	[MASTER_UFS_MEM] = &xm_ufs_mem,
	[SLAVE_A1NOC_SNOC] = &qns_a1noc_snoc,
};

static struct qcom_icc_node * const system_noc_nodes[] = {
	[MASTER_A1NOC_SNOC] = &qnm_aggre1_noc,
	[SLAVE_SNOC_GEM_NOC_SF] = &qns_gemnoc_sf,
};

static struct qcom_icc_node * const gem_noc_nodes[] = {
	[MASTER_APPSS_PROC] = &alm_gpu_tcu_apss,
	[MASTER_SNOC_SF_MEM_NOC] = &qnm_snoc_sf,
	[SLAVE_GEM_NOC_CNOC] = &qns_gem_noc_cnoc,
	[SLAVE_LLCC] = &qns_llcc,
};

static struct qcom_icc_node * const mc_virt_nodes[] = {
	[MASTER_LLCC] = &llcc_mc,
	[SLAVE_EBI1] = &ebi,
};

static struct qcom_icc_node * const cnoc_main_nodes[] = {
	[MASTER_GEM_NOC_CNOC] = &qnm_gemnoc_cnoc,
	[SLAVE_CNOC_CFG] = &qns_cnoc_cfg,
};

static struct qcom_icc_node * const cnoc_cfg_nodes[] = {
	[MASTER_CNOC_CFG] = &qsm_cfg,
	[SLAVE_UFS_MEM_CFG] = &qhs_ufs_mem_cfg,
};

static const struct qcom_icc_desc cliffs_aggre1_noc = {
	.nodes = aggre1_noc_nodes,
	.num_nodes = ARRAY_SIZE(aggre1_noc_nodes),
};

static const struct qcom_icc_desc cliffs_system_noc = {
	.nodes = system_noc_nodes,
	.num_nodes = ARRAY_SIZE(system_noc_nodes),
};

static const struct qcom_icc_desc cliffs_gem_noc = {
	.nodes = gem_noc_nodes,
	.num_nodes = ARRAY_SIZE(gem_noc_nodes),
	.bcms = gem_noc_bcms,
	.num_bcms = ARRAY_SIZE(gem_noc_bcms),
};

static const struct qcom_icc_desc cliffs_mc_virt = {
	.nodes = mc_virt_nodes,
	.num_nodes = ARRAY_SIZE(mc_virt_nodes),
	.bcms = mc_virt_bcms,
	.num_bcms = ARRAY_SIZE(mc_virt_bcms),
};

static const struct qcom_icc_desc cliffs_cnoc_main = {
	.nodes = cnoc_main_nodes,
	.num_nodes = ARRAY_SIZE(cnoc_main_nodes),
};

static const struct qcom_icc_desc cliffs_cnoc_cfg = {
	.nodes = cnoc_cfg_nodes,
	.num_nodes = ARRAY_SIZE(cnoc_cfg_nodes),
	.bcms = cnoc_cfg_bcms,
	.num_bcms = ARRAY_SIZE(cnoc_cfg_bcms),
};

static int cliffs_ufs_probe(struct platform_device *pdev)
{
	return qcom_icc_rpmh_probe(pdev);
}

static const struct of_device_id cliffs_ufs_of_match[] = {
	{ .compatible = "qcom,cliffs-aggre1_noc", .data = &cliffs_aggre1_noc },
	{ .compatible = "qcom,cliffs-system_noc", .data = &cliffs_system_noc },
	{ .compatible = "qcom,cliffs-gem_noc", .data = &cliffs_gem_noc },
	{ .compatible = "qcom,cliffs-mc_virt", .data = &cliffs_mc_virt },
	{ .compatible = "qcom,cliffs-cnoc_main", .data = &cliffs_cnoc_main },
	{ .compatible = "qcom,cliffs-cnoc_cfg", .data = &cliffs_cnoc_cfg },
	{ }
};
MODULE_DEVICE_TABLE(of, cliffs_ufs_of_match);

static struct platform_driver cliffs_ufs_driver = {
	.probe = cliffs_ufs_probe,
	.remove = qcom_icc_rpmh_remove,
	.driver = {
		.name = "qnoc-cliffs-ufs",
		.of_match_table = cliffs_ufs_of_match,
	},
};
module_platform_driver(cliffs_ufs_driver);

MODULE_DESCRIPTION("Qualcomm Cliffs UFS interconnect topology");
MODULE_LICENSE("GPL");
