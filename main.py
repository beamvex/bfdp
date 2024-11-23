import os
import argparse
import bz2
import json
import os
import pyarrow as pa
import pyarrow.parquet as pq


# Function to recursively flatten JSON
def flatten_json(nested_json, parent_key="", sep="."):

    items = []
    for key, value in nested_json.items():
        new_key = f"{parent_key}{sep}{key}" if parent_key else key
        if isinstance(value, dict):
            items.extend(flatten_json(value, new_key, sep=sep).items())
        elif isinstance(value, list):
            if all(isinstance(v, str) for v in value):  # Array of strings
                items.append((new_key, ", ".join(value)))
            else:  # Process nested objects or mixed types
                for i, item in enumerate(value):
                    items.extend(flatten_json(item, f"{new_key}[{i}]", sep=sep).items())
        else:
            items.append((new_key, value))
    return dict(items)


def update_columnar_dict(columnar_data, new_dicts):
    """
    Updates an existing columnar dictionary with new dictionaries.

    Parameters:
        columnar_data (dict): Existing columnar dictionary where keys are column names.
        new_dicts (list): List of new dictionaries to add to the columnar dictionary.

    Returns:
        dict: Updated columnar dictionary.
    """
    # Collect all keys from existing columnar data and new dictionaries
    existing_keys = set(columnar_data.keys())
    new_keys = set(key for d in new_dicts for key in d.keys())
    all_keys = existing_keys.union(new_keys)

    # Ensure all keys exist in the columnar dictionary
    for key in all_keys:
        if key not in columnar_data:
            columnar_data[key] = [None] * len(
                next(iter(columnar_data.values()), [])
            )  # Fill existing rows with None

    # Append new rows to columnar data
    for d in new_dicts:
        for key in all_keys:
            columnar_data[key].append(d.get(key, None))

    return columnar_data


dictOut = {}


def read_bz2_file(dir, file_name, output):

    global dictOut

    file_path = f"{dir}/{file_name}"

    try:

        with bz2.open(file_path, mode="rt", encoding="utf-8") as file:

            for line in file:
                input = line.strip()
                doc = json.loads(input)
                flatdoc = flatten_json(doc)

                dictOut = update_columnar_dict(dictOut, [flatdoc])

                # print(json.dumps(flatdoc, indent=2))

                # exit(255)

    except Exception as e:
        data = []
        print(f"not sure why {file_path} {e}")
        pass


def walk_directory(path, output):
    global dictOut
    fc = 0
    """Walk through the directory and print its contents."""
    for root, dirs, files in os.walk(path):
        # print(f"\nDirectory: {root}")
        for file_name in files:
            # print(f"  [File] {file_name}")
            if file_name.endswith(".bz2") and file_name.startswith("1."):
                print(f"{fc}. processing {file_name}")

                read_bz2_file(root, file_name, output)
                fc = fc + 1

                if fc > 5000:
                    print(json.dumps(dictOut, indent=2))

                    exit(255)


def main():

    global dictOut

    # Set up argument parser to get the directory from the command line
    parser = argparse.ArgumentParser(description="Walk through a directory tree.")
    parser.add_argument("directory", type=str, help="Path to the directory to walk")
    parser.add_argument(
        "output",
        type=str,
        help="Path to the directory to for output",
    )

    args = parser.parse_args()

    # Check if the provided path is a valid directory
    if not os.path.isdir(args.directory):
        print(f"Error: '{args.directory}' is not a valid directory.")
        return

    # Walk through the directory
    walk_directory(args.directory, args.output)

    # Convert to PyArrow Table
    table = pa.Table.from_pydict(dictOut)

    # Write to a Parquet file
    pq.write_table(table, "output.parquet")

    print("Parquet file 'output.parquet' created successfully.")


if __name__ == "__main__":
    main()
