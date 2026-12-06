#!/usr/bin/env python3
"""Patch F13-Kr1pt0n/macbook-pro-touchbar-driver for Linux 7.x on MacBookPro14,2.

1. apple-ib-tb.c: define struct tb_touch before it is used (GCC 'incomplete type').
2. apple-ibridge.c: convert the removed struct acpi_driver into a platform_driver.
3. apple-ibridge.c: use usb_driver_set_configuration() to avoid a probe deadlock.

Usage: patch-touchbar.py <driver-source-dir>
"""
import re, sys, os

src = sys.argv[1] if len(sys.argv) > 1 else '.'

def patch(path, fn):
    p = os.path.join(src, path)
    s = open(p).read()
    new = fn(s)
    if new != s:
        open(p, 'w').write(new)
        print(f'patched {path}')
    else:
        print(f'{path}: nothing to do')

def fix_tb(s):
    if re.search(r'struct tb_touch \{[^}]*\};\s*\n\s*struct appletb_device \{', s):
        return s
    block = re.search(r'\nstruct tb_touch \{\n.*?\n\};\n', s, re.S)
    if not block:
        return s
    s = s.replace(block.group(0), '\n', 1)
    return s.replace('struct appletb_device {', block.group(0).lstrip('\n') + '\nstruct appletb_device {', 1)

def fix_ib(s):
    s = s.replace('ret = usb_set_configuration(udev, target_cv);',
                  'ret = usb_driver_set_configuration(udev, target_cv);')
    if 'appleib_platform_driver' in s:
        return s
    s = s.replace('#include <linux/mfd/core.h>',
                  '#include <linux/mfd/core.h>\n#include <linux/platform_device.h>', 1)
    s = s.replace('static struct appleib_device *appleib_alloc_device(struct acpi_device *acpi_dev)',
                  'static struct device *appleib_parent;\nstatic struct appleib_device *appleib_global;\n\n'
                  'static struct appleib_device *appleib_alloc_device(struct acpi_device *acpi_dev)', 1)
    s = s.replace('ib_dev = devm_kzalloc(&acpi_dev->dev, sizeof(*ib_dev), GFP_KERNEL);',
                  'ib_dev = devm_kzalloc(appleib_parent, sizeof(*ib_dev), GFP_KERNEL);', 1)
    s = s.replace('ret = devm_mfd_add_devices(&acpi->dev, PLATFORM_DEVID_NONE,',
                  'ret = devm_mfd_add_devices(appleib_parent, PLATFORM_DEVID_NONE,', 1)
    s = s.replace('\tacpi->driver_data = ib_dev;\n', '\tappleib_global = ib_dev;\n', 1)
    s = s.replace('struct appleib_device *ib_dev = acpi_driver_data(acpi);',
                  'struct appleib_device *ib_dev = appleib_global;', 1)
    s = s.replace('ib_dev = acpi_driver_data(to_acpi_device(dev));', 'ib_dev = appleib_global;')
    a = s.index('static struct acpi_driver appleib_driver = {')
    b = s.index('module_acpi_driver(appleib_driver)') + len('module_acpi_driver(appleib_driver)')
    new = '''static int appleib_platform_probe(struct platform_device *pdev)
{
	struct acpi_device *adev = ACPI_COMPANION(&pdev->dev);

	if (!adev)
		return -ENODEV;
	appleib_parent = &pdev->dev;
	return appleib_probe(adev);
}

static void appleib_platform_remove(struct platform_device *pdev)
{
	if (appleib_global)
		appleib_remove(ACPI_COMPANION(&pdev->dev));
	appleib_global = NULL;
}

static struct platform_driver appleib_platform_driver = {
	.probe		= appleib_platform_probe,
	.remove		= appleib_platform_remove,
	.driver		= {
		.name			= "apple-ibridge",
		.acpi_match_table	= appleib_acpi_match,
		.pm			= &appleib_pm,
	},
};

module_platform_driver(appleib_platform_driver);'''
    return s[:a] + new + s[b:]

patch('apple-ib-tb.c', fix_tb)
patch('apple-ibridge.c', fix_ib)
