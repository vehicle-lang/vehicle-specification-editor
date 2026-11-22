import os
import re
import sys
import vehicle_lang as vcl
import json
import asyncio
import pickle
import base64
from pathlib import Path
from vehicle_lang import VehicleError
from typing import Sequence, Optional, Callable
from vehicle_lang.list import SpecificationSummary, PropertySummary, list_entities, QuantifiedVariableSummary
from vehicle_lang.compile import compile_specification
from vehicle_lang.typing import QueryFormat
from vehicle_lang.typecheck import typecheck
from vehicle_lang.verify import verify, ProgressEvent
# from ui.vcl_utils import get_resources_info
# from ui.vcl_utils import get_properties_info

CACHE_DIR = os.path.join(os.path.expanduser("~"), ".vehicle")

class VCLBindings:
	"""Python bindings for the Vehicle command-line tool"""
	def __init__(self, vcl_path = None):
		"""Initialize the VCLBindings class"""
		self._vcl_path = vcl_path
		self._verifier_path = None
		self._spec = SpecificationSummary([], [], [], [])

	def serialise(self):
		target = Path(self._vcl_path)
		data_path = Path(target.parent) / ".vehicle-ui-cache" # TODO: Think of a better name

		if data_path.exists():
			with open(data_path, "r") as f:
				data = json.load(f)
				data[target.stem] = base64.b64encode(pickle.dumps(self)).decode("ascii")
				with open(data_path, "w") as f2:
					print(f"Specs pre {self._spec}")
					json.dump(data, f2, indent=2)
		else:
			data = {}
			data[target.stem] = base64.b64encode(pickle.dumps(self)).decode("ascii")
			with open(data_path, "w") as f:
				print(f"Specs pre {self._spec}")
				json.dump(data, f, indent=2)

	@classmethod
	def deserialise(cls, loaded_file):
		target = Path(loaded_file)
		data_path = Path(target.parent) / ".vehicle-ui-cache" # TODO: Think of a better name
		if not data_path.exists():
			return VCLBindings()

		with open(data_path, "r") as f:
			data = json.load(f)

		raw_bytes = base64.b64decode(data[target.stem])
		obj = pickle.loads(raw_bytes)

		if not isinstance(obj, cls):
			raise TypeError(f"Expected {cls.__name__}, got {type(obj).__name__}")

		print(f"Specs post {obj._spec}")
		return obj

	# def compile(self, callback_fn: Callable, finish_fn: Callable, stop_event: asyncio.Event):
	def compile(self) -> str:
		"""
		Compile a VCL specification

		:return: The Marabou query
		"""
		# TODO: Generalise to VNNLIB queries
		return compile_specification(
			path=self.vcl_path,
			target=QueryFormat.Marabou,
			output_file=CACHE_DIR,
			declarations=None, # TODO: Look to see if this should be expanded
			networks=self._spec.networks,
			datasets=self._spec.datasets,
			parameters=self._spec.parameters,
			module_name=None, # TODO: Check if this should be expanded
			cache=CACHE_DIR
		)

	def verify(self):
	# def verify(self, callback_fn: Callable, finish_fn: Callable, stop_event: asyncio.Event):	
		"""Verify a VCL specification"""	
		return verify(
			specification=self._vcl_path,
			solver="Marabou", # TODO: Update to be solver independent
			# TODO: Update to capture and pass solver arguments
			properties=self._spec.properties,
			networks=self._spec.networks,
			datasets=self._spec.datasets,
			parameters=self._spec.parameters,
			cache=CACHE_DIR
		)

	def type_check(self):
		"""Type check a VCL specification"""
		try:
			typecheck(self._vcl_path)
		except VehicleError as e:
			error_str = str(e)
			error_json = json.loads(error_str)
			if "provenance" not in error_json:
				# error is not JSON formatted. This is a syntax error caught by BNFC parser
				match = re.search(r"line (\d+), column (\d+)", error_str)
				if match:
					line, column = [int(g) for g in match.groups()]
					start_col = max(1, column - 3)
					end_col = column + 2

					error_json = [{
						"provenance": {
							"tag": "Provenance",
							"contents": [line, start_col, line, end_col]
						},
						"problem": "Syntax Error",
						"fix": f"fix {error_json}"
					}]
			if not isinstance(error_json, list):
				error_json = [error_json]
			return error_json
		return []

	def resources(self) -> SpecificationSummary:
		"""Get the resources used by the VCLBindings"""
		return list_entities(self._vcl_path)
		# vcl_output = get_resources_info(self._vcl_path)
		# if not vcl_output:
		# 	raise VehicleError("No resources found in VCL file. Something is wrong.")
		# return json.loads(vcl_output)

	def properties(self) -> PropertySummary:
		"""Get the properties in the VCL specification"""
		return list_entities(self._vcl_path).properties
		# vcl_output = get_properties_info(self._vcl_path)
		# if not vcl_output:
		# 	return []
		# return json.loads(vcl_output)
	
	def variables(self) -> QuantifiedVariableSummary:
		"""Get the quantified variables listed in the VCL specification"""
		# TODO: Check this is correct
		return map(lambda x: x.quantifiedVariables, list_entities(self._vcl_path).properties)
		# result = get_properties_info(self._vcl_path)
		# if not result:
		# 	return []
		# result = json.loads(result)
		# vars = set()
		# for item in result:
		# 	vars = vars.union(set(item["quantifiedVariablesInfo"]))
		# return [{"name": var, "tag": "Variable"} for var in vars]

	@property
	def vcl_path(self):
		"""Get the VCL path"""
		return self._vcl_path

	@vcl_path.setter
	def vcl_path(self, value):
		"""Set the VCL path"""
		# Check if the file exists
		if os.path.isfile(value):
			self._vcl_path = value
		else:
			raise FileNotFoundError(f"VCL file not found: {value}")

	@property
	def verifier_path(self):
		"""Get the VCL path"""
		return self._verifier_path

	@verifier_path.setter
	def verifier_path(self, value):
		"""Set the Marabou Verifier path"""
		# Check if the file exists
		if os.path.isfile(value):
			self._verifier_path = value
		else:
			raise FileNotFoundError(f"Verifier binary not found: {value}")

	def set_network(self, name, path):
		"""Add a network to the VCLBindings"""
		if not os.path.isfile(path):
			raise FileNotFoundError(f"Network file not found: {path}")
		self._spec.networks[name] = path

	def set_dataset(self, name, path):
		"""Add a dataset to the VCLBindings"""
		if not os.path.isfile(path):
			raise FileNotFoundError(f"Dataset file not found: {path}")
		self._spec.datasets[name] = path

	def set_parameter(self, name, value):
		"""Add a property to the VCLBindings"""
		self._spec.parameters[name] = value

	def set_properties(self, properties: list[str]):
		"""Set the list of properties to verify"""
		self._spec.properties = properties

	def clear(self):
		"""Clear all networks, datasets, and properties"""
		self._spec.networks.clear()
		self._spec.datasets.clear()
		self._spec.parameters.clear()
		self._spec.properties.clear()


if __name__ == "__main__":
	if len(sys.argv) > 1:
		file_path = sys.argv[1]
	else:
		file_path = Path(__file__).parent.parent / "temp" / "temp.vcl"
	vcl = VCLBindings(file_path)
	vcl.serialise()
	vcl_ = VCLBindings.deserialise(file_path)
    # results = get_resources_info(file_path)
    # print("--------------Resources---------------")
    # print(results)
    # print("--------------Properties---------------")
    # results = get_properties_info(file_path)
    # print(results)
