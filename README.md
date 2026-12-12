# ReliefKB

ReliefKB is an intelligent flood relief decision system built for Knowledge Representation and Reasoning. It evaluates household records collected after a disaster and decides who receives emergency aid fairly, transparently, and within supply limits.

## What It Does

* Classifies households into clear vulnerability and priority groups
* Evaluates eligibility for food packages, shelter kits, hygiene kits, and cash grants
* Resolves rule conflicts where registration rules clash with infant food protection
* Handles exceptions for recent aid recipients who have infants, young children, or disabled members
* Flags missing field data and duplicate identity records without crashing
* Allocates limited shelter kits and cash grants according to priority order
* Generates plain English explanations for every approval, warning, and refusal

## Architecture

ReliefKB combines two knowledge representation approaches with a modular execution pipeline:

1. **Ontology Layer (`ontology/`)**
   Stores the domain vocabulary, household classes, property constraints, and test cases in Turtle format alongside SPARQL competency queries.

2. **Reasoning Engine (`src/`)**
   Applies defeasible logic and specificity rules in separate modules for data loading, classification, eligibility, stock allocation, and explanation generation.

3. **Web Interface (`ui/` and `src/server.py`)**
   Runs a lightweight Python server that serves a clean two dimensional interface for adjusting stock limits and inspecting live rule outcomes.

4. **Analysis Reports (`docs/`)**
   Contains the complete domain analysis, knowledge representation justification, and reasoning traces for all test households.
