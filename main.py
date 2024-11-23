import os
import argparse
import bz2
import json
import os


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


def concat_dicts(dicts):
    """
    Concatenates a list of dictionaries into a columnar format,
    ensuring all keys exist in the final result.

    Parameters:
        dicts (list): List of dictionaries.

    Returns:
        dict: A dictionary where values are concatenated into lists,
              with missing keys filled with None.
    """
    # Collect all unique keys from all dictionaries
    all_keys = set(key for d in dicts for key in d.keys())

    # Initialize columnar data with empty lists for all keys
    columnar_data = {key: [] for key in all_keys}

    # Fill in the columnar data, adding None for missing keys
    for d in dicts:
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

                dictOut = concat_dicts([dictOut, flatdoc])

                # print(json.dumps(flatdoc, indent=2))

                # exit(255)

    except Exception as e:
        data = []
        print(f"not sure why {file_path} {e}")
        pass


def walk_directory(path, output):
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

                if fc > 5:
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

    print(json.dumps(dictOut, indent=2))


if __name__ == "__main__":
    main()
