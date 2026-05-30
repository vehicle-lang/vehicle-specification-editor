import os
import sys
import asyncio
from vehicle_lang import VehicleError
from typing import Sequence, Callable
from vehicle_gui.settings import CACHE_DIR
from vehicle_gui.verification.VerificationOptionsDialog import VerificationOptions

class Runner:
	def __init__(self, command: str,  script: str = "_run_vcl.py", *args: str, **kwargs: str):
		self.script_path = os.path.join(os.path.dirname(__file__), script)
		self.cmd = self.build_command(command, args, kwargs)

	def build_command(self, command: str, args: Sequence[str], kwargs: dict) -> list[str]:
		cmd = [sys.executable, "-u", self.script_path, command]
		cmd.extend(args)

		# Keyword is --option
		for option, value in kwargs.items():
			flag = f"--{option.replace('_', '-')}"
			# Handle networks, datasets, and parameters, which requires flag to be repeated for each name-value pair
			if isinstance(value, dict):
				for name, val in value.items():
					cmd.append(flag)
					cmd.append(f"{name}:{val}")
			# Handle properties, which requires flag to be repeated for each property
			elif isinstance(value, list):
				for item in value:
					cmd.append(flag)
					cmd.append(str(item))
			# Handle other parameters
			else:
				cmd.append(flag)
				cmd.append(str(value))
				
		# Always include JSON output for verify commands
		if command == "verify":
			cmd.append("--json")
		return cmd

	async def run(self, line_reader: Callable, finish_fn: Callable, stop_event: asyncio.Event) -> str:
		process = await asyncio.create_subprocess_exec(
			*self.cmd,
			stdout=asyncio.subprocess.PIPE,
			stderr=asyncio.subprocess.PIPE
		)
		stderr_buffer = ""

		async def stream_output(stream, tag):
			nonlocal stderr_buffer
			while True:
				data_chunk = await stream.read(4096)
				if not data_chunk:
					break
				decoded = data_chunk.decode(errors="replace")
				if tag == "stderr":
					stderr_buffer += decoded
				else:
					line_reader(tag, decoded)

		async def watch_stop():
			while True:
				await asyncio.sleep(0.1)
				if stop_event.is_set():
					print(f"[DEBUG] Stopping process: {self.cmd}")
					try:
						process.terminate()
					except ProcessLookupError:
						pass

		stdout_task = asyncio.create_task(stream_output(process.stdout, "stdout"))
		stderr_task = asyncio.create_task(stream_output(process.stderr, "stderr"))
		stop_task = asyncio.create_task(watch_stop())

		await asyncio.wait([stdout_task, stderr_task, stop_task], return_when=asyncio.FIRST_COMPLETED)

		exit_code = await process.wait()
		if stderr_buffer:
			line_reader("stderr", stderr_buffer)
		finish_fn(exit_code)

	def run_sync(self, command: str, *args: str, **kwargs: str) -> str:
		return asyncio.run(self.run(command, *args, **kwargs))

def verify(
	self, 
	verification_options: VerificationOptions, 
	callback_fn: Callable, 
	finish_fn: Callable, 
	stop_event: asyncio.Event
):	
	"""Verify a VCL specification"""	
	runner = Runner(
		command="verify", 
		specification=self._vcl_path, 
		verifier="Marabou", 
		verifier_location=verification_options.verifier_path, 
		network=self._networks,
		dataset=self._datasets,
		parameter=self._parameters,
		cache=CACHE_DIR,
		property=verification_options.selected_properties,
	)
	asyncio.run(runner.run(
		line_reader=callback_fn, 
		finish_fn=finish_fn,
		stop_event=stop_event,
	))


