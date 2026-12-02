obj-m += n71_s3e_port0_power.o
obj-m += n71_s3e_port0_root_ro.o
obj-m += n71_s3e_p0_gpio_ro.o
obj-m += n71_s3e_p0_iommu_ro.o
obj-m += n71_s3e_p0_mode_ro.o
obj-m += n71_s3e_p0_nvme_mode.o
obj-m += n71_s3e_p0_rootstart.o
obj-m += n71_s3e_dart_compare_ro.o
obj-m += n71_s3e_platform_inventory.o
obj-m += n71_s3e_genpd_attach.o
obj-m += n71_s3e_perst160_low.o
obj-m += n71_s3e_p0_asserted_reset_rootstart.o
obj-m += n71_s3e_phy_stock_ro.o
obj-m += n71_s3e_p0_local_window_compare.o
obj-m += n71_s3e_root_local_4020_ro.o
obj-m += n71_s8000_port1_0210_ro.o
obj-m += n71_s3e_gpt_full_once.o
obj-m += n71_s3e_cq_wrap_once.o
obj-m += n71_s3e_multiblock_once.o

# Private geometry is supplied only for an explicitly selected scan build.
ifneq ($(N71_SCAN_DESCRIPTOR_BLOCKS),)
obj-m += n71_s3e_descriptor_scan_once.o
CFLAGS_n71_s3e_descriptor_scan_once.o += -DN71_SCAN_DESCRIPTOR_BLOCKS=$(N71_SCAN_DESCRIPTOR_BLOCKS) -DN71_SCAN_DESCRIPTOR_REL=$(N71_SCAN_DESCRIPTOR_REL)
endif

# Object references are parsed privately from an accepted retained checkpoint.
ifneq ($(N71_OBJECT_PLAN_HEADER),)
obj-m += n71_s3e_apfs_objects_once.o
CFLAGS_n71_s3e_apfs_objects_once.o += -include $(N71_OBJECT_PLAN_HEADER)
endif
