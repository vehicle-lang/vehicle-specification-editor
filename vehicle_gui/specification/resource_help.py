"""What each card of the Spec page's resources is for, shown by the "?" beside its title."""

from vehicle_gui.settings import RENDERERS_DIR

NETWORKS = (
    "The concrete implementation of each @network declaration in the specification.\n\n"
    "Vehicle reads networks in ONNX format (.onnx). Most training frameworks, e.g. PyTorch and "
    "TensorFlow, can export to it. The network's inputs and outputs must have the sizes declared for it."
)

DATASETS = (
    "The concrete contents of each @dataset declaration in the specification.\n\n"
    "Vehicle reads datasets in IDX format (.idx), the format of the MNIST dataset. Their dimensions "
    "must match the type declared, and they can fill in parameters declared with @parameter(infer=True)."
)

PARAMETERS = (
    "The concrete value for each @parameter declaration in the specification.\n\n"
    "A parameter can be a Bool (true or false), a Nat or Int (a whole number), a Real "
    "(e.g. 0.1) or an Index n (a whole number below n). Parameters declared with "
    "@parameter(infer=True) are worked out from the datasets, so can be left empty."
)

RENDERERS = (
    "How values of each type declared in the specification are drawn on the Verify page, "
    "allowing you to render a counter-example as, e.g. an image, instead of a list of numbers."
)
