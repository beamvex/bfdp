import os
import argparse
import bz2
import json
import pandas as pd
import os

df = pd.DataFrame()


def read_bz2_file(dir, file_name, output):

    global df

    file_path = f"{dir}/{file_name}"

    try:

        print(f"processing {file_path}")

        with bz2.open(file_path, mode="rt", encoding="utf-8") as file:

            df = None

            for line in file:
                input = line.strip()
                doc = json.loads(input)
                dfnew = pd.json_normalize(doc)
                df = pd.concat([df, dfnew], ignore_index=True)

    except Exception as e:
        data = []
        print(f"not sure why {file_path} {e}")
        pass


def walk_directory(path, output):
    """Walk through the directory and print its contents."""
    for root, dirs, files in os.walk(path):
        # print(f"\nDirectory: {root}")
        for file_name in files:
            # print(f"  [File] {file_name}")
            if file_name.endswith(".bz2"):
                read_bz2_file(root, file_name, output)


def main():

    global df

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

    df.to_parquet("flattened.parquet", engine="pyarrow")


if __name__ == "__main__":
    main()
