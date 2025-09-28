import json
import sys

def load_json(filename):
    """Load JSON data from file"""
    with open(filename, "r") as f:
        return json.load(f)

def links_dict(links):
    """
    Build a dictionary for link capacities.
    Example: ("A","S1") -> 10.0
    Links are undirected, so store both (A,S1) and (S1,A).
    """
    link_caps = {}
    for link in links:
        p1, p2 = link["points"]
        cap = link["capacity"]
        link_caps[(p1, p2)] = cap
        link_caps[(p2, p1)] = cap
    return link_caps

def find_circuit(endpoints, circuits, demand, link_caps, link_usage):
    """
    Try to find a possible circuit (path) between endpoints that has enough free capacity.
    If found, reserve the capacity and return the path. Otherwise return None.
    """
    e1, e2 = endpoints

    for circuit in circuits:
        # Must start at e1 and end at e2
        if circuit[0] == e1 and circuit[-1] == e2:
            # Check all links in this path
            can_allocate = True
            for i in range(len(circuit) - 1):
                u, v = circuit[i], circuit[i+1]
                cap = link_caps[(u, v)]
                used = link_usage.get((u, v), 0)
                if used + demand > cap:  # Not enough free capacity
                    can_allocate = False
                    break
            if can_allocate:
                # Reserve capacity on all links
                for i in range(len(circuit) - 1):
                    u, v = circuit[i], circuit[i+1]
                    link_usage[(u, v)] = link_usage.get((u, v), 0) + demand
                    link_usage[(v, u)] = link_usage.get((v, u), 0) + demand
                return circuit
    return None

def release_circuit(circuit, demand, link_usage):
    """Release previously reserved capacity from all links in the circuit."""
    for i in range(len(circuit) - 1):
        u, v = circuit[i], circuit[i+1]
        link_usage[(u, v)] -= demand
        link_usage[(v, u)] -= demand

def main():
    if len(sys.argv) != 2:
        print("Usage: python client.py cs.json")
        sys.exit(1)

    print("Starting simulation...")  # Debug
    data = load_json(sys.argv[1])
    print(f"Loaded JSON keys: {list(data.keys())}")  # Debug

    # Prepare link capacities
    link_caps = links_dict(data["links"])
    link_usage = {}  # Tracks current usage per link

    # Build event list: (time, type, demand_index)
    events = []
    for idx, d in enumerate(data["simulation"]["demands"]):
        events.append((d["start-time"], "alloc", idx))
        events.append((d["end-time"], "dealloc", idx))
    # Sort by time, release first if allocation and release at same time
    events.sort(key=lambda x: (x[0], 0 if x[1] == "dealloc" else 1))

    # To remember which path each demand got
    demand_paths = {}

    # Process events
    event_number = 1
    for time, etype, idx in events:
        d = data["simulation"]["demands"][idx]
        e1, e2 = d["end-points"]
        demand_val = d["demand"]

        if etype == "alloc":
            circuit = find_circuit([e1, e2], data["possible-circuits"], demand_val, link_caps, link_usage)
            if circuit:
                demand_paths[idx] = circuit
                print(f"{event_number}. demand allocation: {e1}<->{e2} st:{time} – successful")
            else:
                print(f"{event_number}. demand allocation: {e1}<->{e2} st:{time} – unsuccessful")
        else:  # dealloc
            if idx in demand_paths:
                circuit = demand_paths[idx]
                release_circuit(circuit, demand_val, link_usage)
                print(f"{event_number}. demand deallocation: {e1}<->{e2} st:{time}")
                del demand_paths[idx]
        event_number += 1

if __name__ == "__main__":
    main()
