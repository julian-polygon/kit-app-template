# SPDX-FileCopyrightText: Copyright (c) 2024 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: LicenseRef-NvidiaProprietary
#
# NVIDIA CORPORATION, its affiliates and licensors retain all intellectual
# property and proprietary rights in and to this material, related
# documentation and any modifications thereto. Any use, reproduction,
# disclosure or distribution of this material and related documentation
# without an express license agreement from NVIDIA CORPORATION or
# its affiliates is strictly prohibited.

# NOTE:
#   omni.kit.test - std python's unittest module with additional wrapping to add
#   suport for async/await tests
#   For most things refer to unittest docs:
#   https://docs.python.org/3/library/unittest.html
import omni.kit.test

# Extension for writing UI tests (to simulate UI interaction)
import omni.kit.ui_test as ui_test

# Import extension python module we are testing with absolute import path,
# as if we are external user (other extension)
import sitetwin.ingest.bim


# Having a test class dervived from omni.kit.test.AsyncTestCase declared on the
# root of module will make it auto-discoverable by omni.kit.test
class Test(omni.kit.test.AsyncTestCase):
    # Before running each test
    async def setUp(self):
        pass

    # After running each test
    async def tearDown(self):
        pass

    # Actual test, notice it is an "async" function, so "await" can be used if needed
    async def test_hello_public_function(self):
        result = sitetwin.ingest.bim.some_public_function(4)
        self.assertEqual(result, 256)

    async def test_bim_convert_window(self):
        from sitetwin.ingest.bim.window import BimConvertWindow

        converted = []
        # Separate title so we don't collide with the extension's own window
        window = BimConvertWindow(on_convert=converted.append, title="BIM Convert Test")
        try:
            await ui_test.human_delay()
            field = ui_test.find("BIM Convert Test//Frame/**/StringField[*]")
            convert = ui_test.find("BIM Convert Test//Frame/**/Button[*].text=='Convert'")
            self.assertIsNotNone(ui_test.find("BIM Convert Test//Frame/**/Button[*].text=='Browse…'"))

            # Disabled until a supported file is entered
            self.assertFalse(convert.widget.enabled)

            field.model.set_value("C:/data/site.ifc")
            await ui_test.human_delay()
            self.assertTrue(convert.widget.enabled)

            await convert.click()
            await ui_test.human_delay()  # conversion runs as a task
            self.assertEqual(converted, ["C:/data/site.ifc"])
        finally:
            window.destroy()

    async def test_convert_to_usd_passes_zup_args(self):
        from unittest import mock

        from omni.kit.converter.common import ConverterStatus
        from sitetwin.ingest.bim import converter

        calls = []

        class FakeCore:
            async def create_converter_task(self, input_path, output_path, args):
                calls.append((input_path, output_path, args))
                return output_path, ConverterStatus(0, "")

        with mock.patch("omni.kit.converter.hoops_core.get_instance", return_value=FakeCore()):
            out = await converter.convert_to_usd("C:/data/site.ifc")

        self.assertEqual(out, "C:/data/site.usd")
        _, output_path, args = calls[0]
        self.assertEqual(output_path, "C:/data/site.usd")
        self.assertEqual(args["upAxis"], "2")
        self.assertEqual(args["sceneOpUpAxis"], "2")
        self.assertEqual(args["sceneOpMetersPerUnit"], "1.0")

    async def test_convert_to_usd_raises_on_failure(self):
        from unittest import mock

        from omni.kit.converter.common import ConverterStatus
        from sitetwin.ingest.bim import converter

        class FailingCore:
            async def create_converter_task(self, input_path, output_path, args):
                return "", ConverterStatus(-1, "A3D_LOAD_CANNOT_ACCESS_CADFILE\n")

        with mock.patch("omni.kit.converter.hoops_core.get_instance", return_value=FailingCore()):
            with self.assertRaisesRegex(RuntimeError, "A3D_LOAD_CANNOT_ACCESS_CADFILE"):
                await converter.convert_to_usd("C:/data/missing.ifc")
