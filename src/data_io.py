from pathlib import Path
import h5py
import numpy as np
import xarray as xr


COMMON_TIR_KEYWORDS = [
    "tir",
    "ir",
    "thermal",
    "brightness_temperature",
    "temperature",
    "temp",
    "cmi",
    "rad",
    "radiance",
    "band13",
    "channel13",
    "bt",
]


def list_netcdf_variables(file_path):
    """
    List variables, dimensions and attributes inside a NetCDF file.
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    dataset = xr.open_dataset(file_path)

    print("\nNetCDF File Opened Successfully")
    print("=" * 60)
    print(f"File: {file_path}")
    print("\nDimensions:")
    print(dataset.dims)

    print("\nVariables:")
    for var_name in dataset.variables:
        variable = dataset[var_name]
        print(f"- {var_name}: shape={variable.shape}, dtype={variable.dtype}")

    print("\nGlobal Attributes:")
    for key, value in dataset.attrs.items():
        print(f"- {key}: {value}")

    dataset.close()


def list_hdf5_variables(file_path):
    """
    List datasets inside an HDF5 file.
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    print("\nHDF5 File Opened Successfully")
    print("=" * 60)
    print(f"File: {file_path}")

    def visitor(name, obj):
        if isinstance(obj, h5py.Dataset):
            print(f"- {name}: shape={obj.shape}, dtype={obj.dtype}")

    with h5py.File(file_path, "r") as file:
        file.visititems(visitor)


def auto_find_tir_variable_netcdf(file_path):
    """
    Try to automatically find a thermal infrared-like variable in NetCDF.
    """
    file_path = Path(file_path)
    dataset = xr.open_dataset(file_path)

    variable_names = list(dataset.data_vars)

    for keyword in COMMON_TIR_KEYWORDS:
        for var_name in variable_names:
            if keyword.lower() in var_name.lower():
                dataset.close()
                return var_name

    # Fallback: return first 2D/3D data variable
    for var_name in variable_names:
        if dataset[var_name].ndim >= 2:
            dataset.close()
            return var_name

    dataset.close()
    return None


def read_netcdf_variable(file_path, variable_name=None):
    """
    Read a selected variable from NetCDF and return numpy array + metadata.

    If variable_name is None, it will try to auto-detect a TIR-like variable.
    """
    file_path = Path(file_path)

    if variable_name is None:
        variable_name = auto_find_tir_variable_netcdf(file_path)

    if variable_name is None:
        raise ValueError("No suitable variable found in NetCDF file.")

    dataset = xr.open_dataset(file_path)

    if variable_name not in dataset.variables:
        dataset.close()
        raise ValueError(f"Variable '{variable_name}' not found in file.")

    variable = dataset[variable_name]
    data = variable.values

    # If data has time/channel dimension, take the first slice for now
    while data.ndim > 2:
        data = data[0]

    data = np.asarray(data, dtype=np.float32)

    metadata = {
        "file_path": str(file_path),
        "variable_name": variable_name,
        "shape": data.shape,
        "dtype": str(data.dtype),
        "variable_attrs": dict(variable.attrs),
        "global_attrs": dict(dataset.attrs),
        "dims": dict(dataset.dims),
    }

    dataset.close()

    return data, metadata


def read_hdf5_variable(file_path, variable_name):
    """
    Read a selected dataset from HDF5 and return numpy array + metadata.
    """
    file_path = Path(file_path)

    with h5py.File(file_path, "r") as file:
        if variable_name not in file:
            raise ValueError(f"Dataset '{variable_name}' not found in HDF5 file.")

        data = file[variable_name][()]

        while data.ndim > 2:
            data = data[0]

        data = np.asarray(data, dtype=np.float32)

        metadata = {
            "file_path": str(file_path),
            "variable_name": variable_name,
            "shape": data.shape,
            "dtype": str(data.dtype),
        }

    return data, metadata


def inspect_file(file_path):
    """
    Inspect .nc, .h5 or .hdf5 file and print useful details.
    """
    file_path = Path(file_path)
    suffix = file_path.suffix.lower()

    if suffix == ".nc":
        list_netcdf_variables(file_path)
        suggested = auto_find_tir_variable_netcdf(file_path)
        print("\nSuggested TIR-like variable:", suggested)

        if suggested:
            data, metadata = read_netcdf_variable(file_path, suggested)
            print("\nRead Test Successful")
            print(f"Selected variable: {metadata['variable_name']}")
            print(f"Extracted frame shape: {metadata['shape']}")
            print(f"Frame min: {float(np.nanmin(data)):.4f}")
            print(f"Frame max: {float(np.nanmax(data)):.4f}")
            print(f"Frame mean: {float(np.nanmean(data)):.4f}")

    elif suffix in [".h5", ".hdf5"]:
        list_hdf5_variables(file_path)

    else:
        raise ValueError("Unsupported file format. Use .nc, .h5 or .hdf5")


def create_demo_netcdf(output_path="data/samples/demo_satellite_tir.nc"):
    """
    Create a small demo NetCDF file that behaves like a satellite TIR frame.

    This is only for testing our M3 reader before real satellite files arrive.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    size = 128
    y, x = np.meshgrid(
        np.linspace(-1, 1, size),
        np.linspace(-1, 1, size),
        indexing="ij",
    )

    cloud = np.exp(-((x - 0.15) ** 2 + (y + 0.10) ** 2) / 0.12)
    plume = 0.55 * np.exp(-((x + 0.35) ** 2 / 0.35 + (y - 0.45) ** 2 / 0.03))

    # Fake brightness temperature in Kelvin
    tir_frame = 290.0 - 45.0 * cloud - 22.0 * plume
    tir_frame = tir_frame.astype(np.float32)

    dataset = xr.Dataset(
        data_vars={
            "TIR1_brightness_temperature": (
                ["y", "x"],
                tir_frame,
                {
                    "units": "K",
                    "long_name": "Demo Thermal Infrared Brightness Temperature",
                    "band": "TIR1",
                    "wavelength": "around 10 micrometer",
                },
            )
        },
        coords={
            "y": np.arange(size),
            "x": np.arange(size),
        },
        attrs={
            "title": "CloudFlow-X Demo Satellite TIR NetCDF",
            "satellite": "DemoSat",
            "sensor": "Demo Thermal Imager",
            "purpose": "Testing NetCDF reader before real GOES/INSAT data",
        },
    )

    dataset.to_netcdf(output_path)
    dataset.close()

    print(f"Demo NetCDF created: {output_path}")


if __name__ == "__main__":
    demo_path = "data/samples/demo_satellite_tir.nc"
    create_demo_netcdf(demo_path)
    inspect_file(demo_path)