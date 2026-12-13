// ad102_rowdump — fallback read-only AD102 fuse-row dumper (kernel module).
//
// Same sequence as adafuse-foldump.c that produced ada-fuse-rows.txt:
// FUSECTRL CMD_READ only; no CMD_WRITE / SENSE_CTRL / DEBUGCTRL writes.
//
//   make -f Makefile.kmod
//   sudo insmod ad102_rowdump.ko
//   sudo dmesg | sed -n '/FUSE_DUMP: BEGIN/,/FUSE_DUMP: END/p' | sed 's/.*FUSE_DUMP: //' > rows.txt
//
// KFUSE rows 0x340..0x3FF are never read; they are printed as zeros.
//   sudo rmmod ad102_rowdump
//
// Optional: insmod ad102_rowdump.ko devid=0x2684
#include <linux/module.h>
#include <linux/kernel.h>
#include <linux/pci.h>
#include <linux/io.h>
#include <linux/delay.h>

#define PFX "FUSE_DUMP: "
#define R_FUSECTRL  0x00820000
#define R_FUSEADDR  0x00820004
#define R_FUSERDATA 0x00820008
#define CMD_IDLE 0x0
#define CMD_READ 0x1
#define STATE_MASK (0x1Fu << 16)
#define STATE_IDLE (4u << 16)

static int devid;
module_param(devid, int, 0444);
MODULE_PARM_DESC(devid, "PCI device id (default: try 0x2684/0x2685/0x2689)");

static int rdrow(void __iomem *b, u32 row, u32 *v)
{
	int t;
	writel(CMD_IDLE, b + R_FUSECTRL);
	writel(row & 0x3FF, b + R_FUSEADDR);
	writel(CMD_READ, b + R_FUSECTRL);
	for (t = 0; t < 1000; t++) {
		if ((readl(b + R_FUSECTRL) & STATE_MASK) == STATE_IDLE)
			break;
		udelay(10);
	}
	if (t == 1000)
		return -1;
	*v = readl(b + R_FUSERDATA);
	return 0;
}

static int __init fd_init(void)
{
	struct pci_dev *d = NULL;
	void __iomem *b;
	int i, n = 0;
	u32 v;
	static const u16 ids[] = {0x2684, 0x2685, 0x2689, 0x26B1, 0x26B2, 0x26B3};
	u16 id = (u16)devid;

	if (id)
		d = pci_get_device(PCI_VENDOR_ID_NVIDIA, id, NULL);
	else
		for (i = 0; i < ARRAY_SIZE(ids) && !d; i++)
			d = pci_get_device(PCI_VENDOR_ID_NVIDIA, ids[i], NULL);
	if (!d)
		return -ENODEV;
	b = pci_iomap(d, 0, 0);
	if (!b) {
		pci_dev_put(d);
		return -ENOMEM;
	}
	pr_info(PFX "BEGIN rows=1024\n");
	pr_info(PFX "# pci_device=0x%04x\n", d->device);
	/* KFUSE rows 0x340..0x3FF are per-device HDCP key material: never read them. */
	for (i = 0; i < 0x340; i++) {
		if (rdrow(b, i, &v)) {
			pr_err(PFX "row %d timeout\n", i);
			break;
		}
		if (v)
			n++;
		pr_info(PFX "R %d %08X\n", i, v);
	}
	for (i = 0x340; i < 1024; i++) {
		pr_info(PFX "R %d 00000000\n", i);
	}
	pr_info(PFX "# KFUSE rows 0x340..0x3FF are synthetic zeros (not read, not captured)\n");
	pr_info(PFX "END nonzero=%d\n", n);
	writel(CMD_IDLE, b + R_FUSECTRL);
	pci_iounmap(d, b);
	pci_dev_put(d);
	return 0;
}

static void __exit fd_exit(void) { }

MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Read-only NVIDIA AD102 fuse-row dumper (CMD_READ only)");
module_init(fd_init);
module_exit(fd_exit);
