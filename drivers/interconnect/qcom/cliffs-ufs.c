// SPDX-License-Identifier: GPL-2.0-only
/*
 * Minimal Cliffs interconnect topology required by the UFS controller.
 *
 * The complete downstream Cliffs NoC driver contains display, camera, PCIe,
 * and modem fabrics. The first-stage UFS path only needs the storage route
 * below, so keep this provider small while the remaining fabrics are ported.
 */

#include <dt-bindings/interconnect/qcom,cliffs.h>
#include <linux/interconnect-provider.h>
#include <linux/module.h>
#include <linux/of.h>
#include <linux/of_device.h>
#include <linux/platform_device.h>

#include "icc-rpmh.h"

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

static struct qcom_icc_node * const aggre1_noc_nodes[] = {
	[MASTER_UFS_MEM] = &xm_ufs_mem,
	[SLAVE_A1NOC_SNOC] = &qns_a1noc_snoc,
};

static struct qcom_icc_node * const system_noc_nodes[] = {
	[MASTER_A1NOC_SNOC] = &qnm_aggre1_noc,
	[SLAVE_SNOC_GEM_NOC_SF] = &qns_gemnoc_sf,
};

static struct qcom_icc_node * const gem_noc_nodes[] = {
	[MASTER_SNOC_SF_MEM_NOC] = &qnm_snoc_sf,
	[SLAVE_LLCC] = &qns_llcc,
};

static struct qcom_icc_node * const mc_virt_nodes[] = {
	[MASTER_LLCC] = &llcc_mc,
	[SLAVE_EBI1] = &ebi,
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
};

static const struct qcom_icc_desc cliffs_mc_virt = {
	.nodes = mc_virt_nodes,
	.num_nodes = ARRAY_SIZE(mc_virt_nodes),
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
