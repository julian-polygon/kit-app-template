"""BIM/CAD -> USD conversion through the HOOPS core converter."""

import os
from typing import Optional

# Converter args (FileFormatArguments, all strings). Checked against
# omni.kit.converter.hoops_core 512.2.1 (impl/options.py):
#  - HoopsOptions.parse() only picks UpAxis.eZup when BOTH "upAxis" and
#    "sceneOpUpAxis" are 2 (0 = file default, 1 = Y, 2 = Z); setting just one
#    leaves the converter on the file default.
#  - "sceneOpUpAxis"/"sceneOpMetersPerUnit" also drive the scene-optimizer
#    pass, which writes the stage's upAxis/metersPerUnit metadata.
HOOPS_ARGS = {
    "upAxis": "2",
    "sceneOpUpAxis": "2",
    "sceneOpMetersPerUnit": "1.0",
}


def default_output_path(input_path: str) -> str:
    """site.ifc -> site.usd next to the source file (works for local paths and URLs)."""
    root, _ext = os.path.splitext(input_path)
    return f"{root}.usd"


async def convert_to_usd(input_path: str, output_path: Optional[str] = None) -> str:
    """Convert a BIM/CAD file to a Z-up, meters USD file.

    Returns the URL of the written USD file. Raises RuntimeError on failure.
    The conversion itself runs on the converter's background thread.
    """
    from omni.kit.converter.hoops_core import get_instance

    core = get_instance()
    if core is None:
        raise RuntimeError("omni.kit.converter.hoops_core is not loaded")

    output_path = output_path or default_output_path(input_path)
    # create_converter_task returns a coroutine -> (output_url, ConverterStatus)
    output_url, status = await core.create_converter_task(input_path, output_path, dict(HOOPS_ARGS))
    if not output_url:
        raise RuntimeError(f"HOOPS error {status.error_code}: {status.error_msg.strip()}")
    return output_url
