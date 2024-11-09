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

wins = 0
losses = 0
profit = 0


def runnerTrans(data):

    global losses, profit, wins

    KEYS = {"name": {}, "bsp": {}, "status": {}}

    runners = []
    result = {"runners": runners}

    highestOdds = 0

    for runner in data:
        runRes = {"name": runner["name"]}

        for key in KEYS:

            if "trans" in KEYS[key]:
                runRes[key] = KEYS[key]["trans"](runner[key])
            else:
                runRes[key] = runner[key]

            if key == "status" and runner[key] == "WINNER":
                result["winner"] = runner["name"]
                result["winnerOdds"] = runner["bsp"]

            if key == "bsp" and runner[key] > highestOdds:
                highestOdds = runner["bsp"]
                result["highest"] = runner["name"]
                result["highestOdds"] = runner["bsp"]

        runners.append(runRes)

    if result["highestOdds"] > 5.5:

        if result["winner"] == result["highest"]:
            wins += 1
            profit += result["highestOdds"] - 1
        else:
            losses += 1
            profit += -1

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

        result = {}

        for key in KEYS:

            outname = key
            if "outname" in KEYS[key]:
                outname = KEYS[key]["outname"]

            if "trans" in KEYS[key]:
                result[outname] = KEYS[key]["trans"](last[key])
            else:
                result[outname] = last[key]

        # print(json.dumps(result, indent=4, sort_keys=True))

        eventName = result["eventName"]
        marketTime = result["marketTime"]
        winner = result["result"]["winner"]
        highest = result["result"]["highest"]
        winnerOdds = result["result"]["winnerOdds"]
        highestOdds = result["result"]["highestOdds"]
        marketType = last["marketType"]

        writetofile(
            "output.csv",
            f"{id}|{marketType}|{marketTime}|{eventName}|{winner}|{winnerOdds}|{highest}|{highestOdds}|{wins}|{losses}|£{profit}\n",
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
        writetofile("output.json", pretty_json, True)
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
                data.append(doc)

            if "1.23350675" in file_name:
                pretty_print(data)
            calc(data)
            data = []
    except Exception as e:
        # print(f"not sure why {file_path} {e}")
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


if __name__ == "__main__":
    main()
