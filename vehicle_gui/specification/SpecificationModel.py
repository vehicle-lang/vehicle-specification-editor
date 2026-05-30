from pathlib import Path
from typing import Optional, TypeAlias

from PyQt6.QtCore import QObject, pyqtSignal

import vehicle_lang as vcl
from vehicle_lang.error import VehicleUserError
from vehicle_lang.list import SpecificationSummary

TypingResult: TypeAlias = SpecificationSummary | list[VehicleUserError] | None

class SpecificationStateSignals(QObject):
	"""
	Signals emitted by the SpecificationStateModel when its state changes.
	"""
	specification_path_changed = pyqtSignal(object) # Optional[Path]
	specification_typing_result_changed = pyqtSignal(object) # TypingResult

class SpecificationModel:
	"""
	Python bindings for the Vehicle command-line tool
	"""

	signals : SpecificationStateSignals
	_specification_path: Optional[Path]
	_specification_typing_result: Optional[TypingResult]

	def __init__(self):
		self.signals = SpecificationStateSignals()
		self._specification_path = None
		self._specification_typing_result = None

	def get_specification_path(self) -> Optional[Path]:
		"""Get the path to the VCL specification file."""
		return self._specification_path

	def set_specification_path(self, path: Optional[Path|str]) -> None:
		"""Set the path to the VCL specification file."""
		self._specification_path = Path(path) if path else None
		self.signals.specification_path_changed.emit(self._specification_path)

	def get_specification_summary(self) -> Optional[SpecificationSummary]:
		"""Get the specification summary if it exists."""
		if isinstance(self._specification_typing_result, SpecificationSummary):
			return self._specification_typing_result
		return None

	def set_specification_typing_result(self, result: TypingResult) -> None:
		"""Set the typing result, which includes the specification summary or errors."""
		self._specification_typing_result = result
		self.signals.specification_typing_result_changed.emit(result)

	def type_check(self):
		"""Type check a VCL specification"""
		try:
			specification_summary = vcl.list_entities(self._specification_path)
			self.set_specification_typing_result(specification_summary)
		except VehicleUserError as error:
			self.set_specification_typing_result([error])
			return