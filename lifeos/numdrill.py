"""Numeric drills for Neural Nets and Computer Vision: made from a seed, answered with one number, graded locally.

Every question carries its answer, the decimals it is rounded to (`dp`) and a short worked solution, so the grader needs
no key on disk and a wrong answer shows how to get there. Only the standard library is used; no code you type is run."""
import math


def sigmoid(z):
    return 1 / (1 + math.exp(-z))


def softmax_p(logits, i):
    m = max(logits)
    exps = [math.exp(x - m) for x in logits]
    return exps[i] / sum(exps)


def dense_params(n_in, n_out):
    return n_in * n_out + n_out


def conv_out(size, k, stride, pad):
    return (size - k + 2 * pad) // stride + 1


def conv_params(k, c_in, c_out):
    return k * k * c_in * c_out + c_out


def receptive_field(k, layers):
    return layers * (k - 1) + 1


def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union


def f1(tp, fp, fn):
    return 2 * tp / (2 * tp + fp + fn)


def _q(topic, prompt, answer, dp, solution):
    return {"topic": topic, "type": "num", "prompt": prompt, "answer": round(answer, dp) if dp else int(round(answer)),
            "dp": dp, "solution": solution}


def _vec(rng, n, lo=-3, hi=3):
    return [rng.randint(lo, hi) for _ in range(n)]


def _neuron(rng):
    w, x, b = _vec(rng, 3), _vec(rng, 3), rng.randint(-3, 3)
    z = sum(p * q for p, q in zip(w, x)) + b
    return _q("neuron relu", f"A neuron has weights {w}, inputs {x} and bias {b}, with a ReLU activation. What is its output?",
              max(0, z), 0, f"z = w·x + b = {z}; ReLU(z) = max(0, z) = {max(0, z)}.")


def _sigmoid(rng):
    z = rng.randint(-4, 4)
    return _q("sigmoid", f"What is sigmoid({z}) = 1 / (1 + e^-{z})? Round to 3 decimals.", sigmoid(z), 3,
              f"1 / (1 + e^{-z}) = {sigmoid(z):.3f}.")


def _softmax(rng):
    logits = _vec(rng, 3, 0, 4)
    i = rng.randrange(3)
    return _q("softmax", f"Logits are {logits}. What is the softmax probability of class {i} (counting from 0)? Round to 3 decimals.",
              softmax_p(logits, i), 3, f"e^{logits[i]} divided by the sum of e^x over all logits = {softmax_p(logits, i):.3f}.")


def _cross_entropy(rng):
    p = rng.choice([0.1, 0.2, 0.25, 0.4, 0.5, 0.8])
    return _q("cross-entropy", f"A classifier gives the true class probability {p}. What is the cross-entropy loss -ln(p)? Round to 3 decimals.",
              -math.log(p), 3, f"-ln({p}) = {-math.log(p):.3f}.")


def _grad_step(rng):
    w, g, lr = rng.randint(-5, 5), rng.randint(-6, 6), rng.choice([0.1, 0.5, 0.25])
    return _q("gradient step", f"A weight is {w} and its gradient is {g}. After one gradient descent step with learning rate {lr}, what is the weight?",
              w - lr * g, 3, f"w - lr·g = {w} - {lr}·{g} = {w - lr * g:g}.")


def _dense(rng):
    n_in, n_out = rng.choice([4, 8, 16, 64, 128, 784]), rng.choice([2, 10, 32, 64])
    return _q("parameter count", f"A dense layer maps {n_in} inputs to {n_out} outputs with biases. How many parameters does it have?",
              dense_params(n_in, n_out), 0, f"{n_in}·{n_out} weights + {n_out} biases = {dense_params(n_in, n_out)}.")


def _mse(rng):
    n = 3
    y, t = _vec(rng, n, 0, 6), _vec(rng, n, 0, 6)
    v = sum((a - b) ** 2 for a, b in zip(y, t)) / n
    return _q("mse", f"Predictions are {y} and targets {t}. What is the mean squared error? Round to 3 decimals.", v, 3,
              f"Squared errors {[(a - b) ** 2 for a, b in zip(y, t)]}, mean = {v:.3f}.")


def _linear_grad(rng):
    w, x, y = rng.randint(-3, 3), rng.randint(1, 4), rng.randint(-4, 4)
    g = (w * x - y) * x
    return _q("backprop", f"A linear neuron predicts ŷ = w·x with w={w}, x={x}; the target is y={y} and the loss is ½(ŷ - y)². What is dL/dw?",
              g, 0, f"dL/dw = (ŷ - y)·x = ({w * x} - {y})·{x} = {g}.")


NEURAL = [_neuron, _sigmoid, _softmax, _cross_entropy, _grad_step, _dense, _mse, _linear_grad]


def _conv_size(rng):
    size, k, s, p = rng.choice([28, 32, 64]), rng.choice([3, 5]), rng.choice([1, 2]), rng.choice([0, 1, 2])
    out = conv_out(size, k, s, p)
    return _q("conv output size", f"A {size}×{size} image goes through a {k}×{k} convolution with stride {s} and padding {p}. What is the output width?",
              out, 0, f"floor(({size} - {k} + 2·{p}) / {s}) + 1 = {out}.")


def _conv_params(rng):
    k, ci, co = rng.choice([1, 3, 5]), rng.choice([1, 3, 16, 32]), rng.choice([8, 16, 64])
    return _q("conv parameters", f"A convolution has {k}×{k} kernels, {ci} input channels, {co} output channels and one bias per output channel. How many parameters?",
              conv_params(k, ci, co), 0, f"{k}·{k}·{ci}·{co} + {co} = {conv_params(k, ci, co)}.")


def _patch(rng):
    patch = [[rng.randint(0, 3) for _ in range(3)] for _ in range(3)]
    ker = [[rng.randint(-1, 1) for _ in range(3)] for _ in range(3)]
    v = sum(patch[i][j] * ker[i][j] for i in range(3) for j in range(3))
    return _q("convolution value", f"Image patch {patch} and kernel {ker}. What is the convolution output at this position (multiply element by element, then add)?",
              v, 0, f"Sum of element-wise products = {v}.")


def _pool(rng):
    patch = [[rng.randint(0, 9) for _ in range(4)] for _ in range(4)]
    tl = max(patch[0][0], patch[0][1], patch[1][0], patch[1][1])
    br = max(patch[2][2], patch[2][3], patch[3][2], patch[3][3])
    return _q("max pooling", f"A 4×4 feature map {patch} goes through 2×2 max pooling with stride 2. What is the sum of the top-left and bottom-right outputs?",
              tl + br, 0, f"Top-left max = {tl}, bottom-right max = {br}, sum = {tl + br}.")


def _rf(rng):
    k, n = rng.choice([3, 5]), rng.choice([2, 3, 4])
    return _q("receptive field", f"{n} stacked {k}×{k} convolutions with stride 1. What width of the input does one output pixel see?",
              receptive_field(k, n), 0, f"{n}·({k} - 1) + 1 = {receptive_field(k, n)}.")


def _iou(rng):
    a = (0, 0, rng.randint(3, 6), rng.randint(3, 6))
    b = (rng.randint(1, 3), rng.randint(1, 3), a[2] + rng.randint(1, 3), a[3] + rng.randint(1, 3))
    v = iou(a, b)
    return _q("iou", f"Box A is {a} and box B is {b} (x1, y1, x2, y2). What is their IoU? Round to 3 decimals.", v, 3,
              f"Intersection over union = {v:.3f}.")


def _f1(rng):
    tp, fp, fn = rng.randint(3, 12), rng.randint(0, 6), rng.randint(0, 6)
    return _q("f1 score", f"A detector has {tp} true positives, {fp} false positives and {fn} false negatives. What is the F1 score? Round to 3 decimals.",
              f1(tp, fp, fn), 3, f"2·TP / (2·TP + FP + FN) = {f1(tp, fp, fn):.3f}.")


def _normalise(rng):
    mean, std = rng.choice([100, 120, 128]), rng.choice([20, 40, 64])
    x = mean + std * rng.randint(-2, 2) + rng.choice([0, 10])
    v = (x - mean) / std
    return _q("normalisation", f"A pixel is {x}, the dataset mean is {mean} and the standard deviation is {std}. What is the normalised value? Round to 3 decimals.",
              v, 3, f"({x} - {mean}) / {std} = {v:.3f}.")


VISION = [_conv_size, _conv_params, _patch, _pool, _rf, _iou, _f1, _normalise]
GENERATORS = {"neural": NEURAL, "vision": VISION}


def questions(subject, seed, count, order=()):
    """`count` numeric questions; topics you missed come first, then the rest in a fixed rotation."""
    import random
    rng = random.Random(seed * 7919 + (1 if subject == "neural" else 2))
    gens = GENERATORS[subject]
    probe = random.Random(0)
    names = [g(probe)["topic"] for g in gens]
    ranked = sorted(range(len(gens)), key=lambda i: order.index(names[i]) if names[i] in order else len(order))
    return [gens[ranked[i % len(gens)]](rng) for i in range(count)]
