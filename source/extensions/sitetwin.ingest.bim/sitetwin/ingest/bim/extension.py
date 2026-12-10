# SPDX-FileCopyrightText: Copyright (c) 2024 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: LicenseRef-NvidiaProprietary
#
# NVIDIA CORPORATION, its affiliates and licensors retain all intellectual
# property and proprietary rights in and to this material, related
# documentation and any modifications thereto. Any use, reproduction,
# disclosure or distribution of this material and related documentation
# without an express license agreement from NVIDIA CORPORATION or
# its affiliates is strictly prohibited.

import omni.ext

from .converter import convert_to_usd
from .window import BimConvertWindow


# Functions and vars are available to other extensions as usual in python:
# `sitetwin.ingest.bim.some_public_function(x)`
def some_public_function(x: int):
    """This is a public function that can be called from other extensions."""
    print(f"[sitetwin.ingest.bim] some_public_function was called with {x}")
    return x ** x


# Any class derived from `omni.ext.IExt` in the top level module (defined in
# `python.modules` of `extension.toml`) will be instantiated when the extension
# gets enabled, and `on_startup(ext_id)` will be called. Later when the
# extension gets disabled on_shutdown() is called.
class MyExtension(omni.ext.IExt):
    """Shows the BIM Convert window."""

    def on_startup(self, _ext_id):
        """This is called every time the extension is activated."""
        print("[sitetwin.ingest.bim] Extension startup")
        self._window = BimConvertWindow(on_convert=convert_to_usd)

    def on_shutdown(self):
        """This is called every time the extension is deactivated. It is used
        to clean up the extension state."""
        print("[sitetwin.ingest.bim] Extension shutdown")
        if self._window:
            self._window.destroy()
            self._window = None
