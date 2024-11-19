import os
import argparse
import bz2
import json
import hashlib
import os
import re


def extractName(runner):
    # Regular expression pattern with groups
    pattern = r"(\d{1,2}\. )(.*)"

    # Use re.search() to find the first match
    match = re.search(pattern, runner)

    if match:
        # Extracting groups
        return match.group(2)


def create_directory(path):
    try:
        os.makedirs(path, exist_ok=True)
        print(f"Directory '{path}' created successfully.")
    except OSError as e:
        print(f"Error creating directory '{path}': {e}")


def saveRunnerData(data, output):

    for runner in data["result"]["runners"]:
        create_directory(output + extractName(runner["name"]))

    pass


def runnerTrans(data):

    KEYS = {"name": {}, "bsp": {"default": 1.01}, "status": {}}

    runners = []
    result = {"runners": runners}

    over = 0

    for runner in data:
        runRes = {"name": runner["name"]}

        bsp = runner["bsp"] if "bsp" in runner else KEYS["bsp"]["default"]

        prob = 100 / bsp

        over = over + prob

        print(f"{runner['name']} {bsp} {prob}")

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

    print(f"over is {over}")

    exit(255)

    return result


races = {}


def calc(data):

    global losses, profit, wins, races

    KEYS = {
        "eventName": {},
        "marketTime": {},
        "runners": {"trans": runnerTrans, "outname": "result"},
    }

    for row in data:
        print(json.dumps(row, indent=2))

    exit(255)

    last = data[0]["mc"][0]["marketDefinition"]

    id = data[0]["mc"][0]["id"]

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


def writetofile(filename, text, append=True):
    mode = "a" if append else "w"

    with open(filename, mode) as file:
        file.write(text)


total = 0
count = 0


def read_bz2_file(dir, file_name, output):

    global total, count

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
                # writetofile("output.json", json.dumps(race, indent=4), False)
                # saveRunnerData(race, output)
                # exit(255)
                if "winnerOdds" in race["result"]:
                    for runner in race["result"]["runners"]:
                        if runner["bsp"] > 0.5:
                            count = count + 1
                    if race["result"]["winnerOdds"] > 0.5:
                        total = total + (race["result"]["winnerOdds"] * 1.0)
                        print(total, count)
                    pass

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


if __name__ == "__main__":
    main()
