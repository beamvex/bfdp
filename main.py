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


def runnerTrans(data):

    global losses, profit, wins

    KEYS = {"name": {}, "bsp": {"default": 0}, "status": {}}

    runners = []
    result = {"runners": runners}

    highestOdds = 0

    for runner in data:
        runRes = {"name": runner["name"]}

        for key in KEYS:

            if "trans" in KEYS[key]:
                runRes[key] = KEYS[key]["trans"](runner[key])
            else:
                runRes[key] = runner[key] if key in runner else KEYS[key]["default"]

            if key == "status" and runner[key] == "WINNER":
                result["winner"] = runner["name"]
                result["winnerOdds"] = (
                    runner["bsp"] if "bsp" in runner else KEYS["bsp"]["default"]
                )

        runners.append(runRes)

    return result


races = {}


def calc(data):

    global losses, profit, wins, races

    KEYS = {
        "eventName": {},
        "marketTime": {},
        "runners": {"trans": runnerTrans, "outname": "result"},
    }

    last = data[-1]["mc"][0]["marketDefinition"]

    id = data[-1]["mc"][0]["id"]

    if id in races:
        return
    races[id] = True

    if last["countryCode"] == "GB" and last["marketType"] == "WIN":

        result = {"raceId": id, "id": hashlib.sha256(id.encode()).hexdigest()}

        for key in KEYS:

            outname = key
            if "outname" in KEYS[key]:
                outname = KEYS[key]["outname"]

            if "trans" in KEYS[key]:
                result[outname] = KEYS[key]["trans"](last[key])
            else:
                result[outname] = last[key]

        return result


def write_json_to_elasticsearch(index_name, json_data):
    """Write JSON data to Elasticsearch."""
    actions = []

    for entry in json_data:
        actions.append({"_index": index_name, "_id": entry["id"], "_source": entry})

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
        writetofile("output.json", pretty_json, True)
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON: {e}")


data = []


def read_bz2_file(dir, file_name):

    global data

    file_path = f"{dir}/{file_name}"

    try:

        with bz2.open(file_path, mode="rt", encoding="utf-8") as file:

            filedata = []

            for line in file:
                input = line.strip()
                doc = json.loads(input)
                filedata.append(doc)

            race = calc(filedata)

            if race != None:
                pretty_print(race)

                data.append(race)

            if len(data) > 1000:
                write_json_to_elasticsearch("races", data)
                data = []

    except Exception as e:
        data = []
        print(f"not sure why {file_path} {e}")
        pass


def walk_directory(path):
    """Walk through the directory and print its contents."""
    for root, dirs, files in os.walk(path):
        # print(f"\nDirectory: {root}")
        for file_name in files:
            # print(f"  [File] {file_name}")
            if file_name.endswith(".bz2"):
                read_bz2_file(root, file_name)


def main():

    global data

    writetofile("output.json", "", False)
    writetofile(
        "output.csv",
        "id|type|time|name|winner|odds|highest|highestOdds|wins|losses|profit\n",
        False,
    )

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

    write_json_to_elasticsearch("races", data)
    data = []


if __name__ == "__main__":
    main()
