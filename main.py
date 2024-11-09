import os
import argparse
import bz2
from elasticsearch import Elasticsearch, helpers
import json
import hashlib

# Initialize Elasticsearch client
es = Elasticsearch(
    hosts=["http://localhost:9200"],
)


def write_json_to_elasticsearch(index_name, json_data):
    """Write JSON data to Elasticsearch."""
    actions = []

    for entry in json_data:
        actions.append({"_index": index_name, "_source": entry})

    helpers.bulk(es, actions)
    print(f"Successfully indexed {len(actions)} documents to '{index_name}'")


def writetofile(filename, text, append=True):
    mode = "a" if append else "w"

    with open(filename, mode) as file:
        file.write(text)


def pretty_print(data):
    try:

        # Pretty-print the parsed JSON with indentation
        pretty_json = json.dumps(data, indent=4, sort_keys=True)
        writetofile("output.json", pretty_json, False)
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON: {e}")


data = []


def read_bz2_file(dir, file_name):

    file_path = f"{dir}/{file_name}"

    try:

        global data

        with bz2.open(file_path, mode="rt", encoding="utf-8") as file:

            for line in file:
                input = line.strip()

            doc = json.loads(input)

            hash_obj = hashlib.sha256(file_name.encode())
            hash_hex = hash_obj.hexdigest()

            doc["id"] = hash_hex

            data.append(doc)

            if len(data) > 0:
                pretty_print(data)
                write_json_to_elasticsearch("races", data)
                data = []
    except Exception as e:
        print(f"not sure why {file_path} {e}")


def walk_directory(path):
    """Walk through the directory and print its contents."""
    for root, dirs, files in os.walk(path):
        print(f"\nDirectory: {root}")
        for file_name in files:
            print(f"  [File] {file_name}")
            if file_name.endswith(".bz2"):
                read_bz2_file(root, file_name)


def main():

    # Set up argument parser to get the directory from the command line
    parser = argparse.ArgumentParser(description="Walk through a directory tree.")
    parser.add_argument("directory", type=str, help="Path to the directory to walk")
    args = parser.parse_args()

    # Check if the provided path is a valid directory
    if not os.path.isdir(args.directory):
        print(f"Error: '{args.directory}' is not a valid directory.")
        return

    # Walk through the directory
    walk_directory(args.directory)


if __name__ == "__main__":
    main()
