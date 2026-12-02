"""Numeric drills for Neural Nets, Computer Vision, Robotics and Cloud: made from a seed, answered with one number, graded locally.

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


def fk_x(l1, l2, a, b):
    """x of the tip of a two-link planar arm; angles in degrees, the second measured from the first link."""
    return l1 * math.cos(math.radians(a)) + l2 * math.cos(math.radians(a + b))


def diff_drive(vl, vr, track):
    """Forward speed and turn rate of a differential-drive robot."""
    return (vr + vl) / 2, (vr - vl) / track


def pid(kp, ki, kd, error, integral, d_error):
    return kp * error + ki * integral + kd * d_error


def rotate_x(x, y, deg):
    return x * math.cos(math.radians(deg)) - y * math.sin(math.radians(deg))


def kalman_gain(p, r):
    return p / (p + r)


HOURS_PER_MONTH = 730
MINUTES_PER_30_DAYS = 43200


def monthly_cost(n, hourly):
    return n * hourly * HOURS_PER_MONTH


def series_availability(parts):
    out = 1.0
    for a in parts:
        out *= a / 100
    return out * 100


def parallel_availability(a, n):
    return (1 - (1 - a / 100) ** n) * 100


def downtime_minutes(a):
    return (1 - a / 100) * MINUTES_PER_30_DAYS


def transfer_seconds(gb, mbps):
    return gb * 8000 / mbps


def instances_needed(rps, per_instance):
    return -(-rps // per_instance)


def subnet_hosts(prefix):
    """Usable addresses in a cloud subnet; the provider keeps 5 per subnet."""
    return 2 ** (32 - prefix) - 5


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


def _fk(rng):
    l1, l2, a, b = rng.randint(1, 5), rng.randint(1, 5), rng.choice([0, 30, 45, 60, 90]), rng.choice([30, 45, 60, 90])
    v = fk_x(l1, l2, a, b)
    return _q("forward kinematics", f"A planar arm has links of {l1} and {l2} units. Joint 1 is {a}° from the x-axis and joint 2 is {b}° further. What is the x position of the tip? Round to 3 decimals.",
              v, 3, f"x = {l1}·cos({a}°) + {l2}·cos({a + b}°) = {v:.3f}.")


def _drive_v(rng):
    vl, vr = rng.randint(1, 9) / 10, rng.randint(1, 9) / 10
    v = diff_drive(vl, vr, 1)[0]
    return _q("drive speed", f"A differential-drive robot has a left wheel at {vl} m/s and a right wheel at {vr} m/s. What is its forward speed in m/s? Round to 2 decimals.",
              v, 2, f"v = (vL + vR) / 2 = ({vl} + {vr}) / 2 = {v:.2f}.")


def _drive_w(rng):
    vl, vr, track = rng.randint(1, 9) / 10, rng.randint(1, 9) / 10, rng.choice([0.2, 0.25, 0.4, 0.5])
    w = diff_drive(vl, vr, track)[1]
    return _q("turn rate", f"Wheels at {vl} m/s (left) and {vr} m/s (right), {track} m apart. What is the turn rate in rad/s (positive = left)? Round to 3 decimals.",
              w, 3, f"ω = (vR - vL) / track = ({vr} - {vl}) / {track} = {w:.3f}.")


def _pid(rng):
    kp, ki, kd, e, i, d = rng.randint(1, 5), rng.randint(0, 3), rng.randint(0, 4), rng.randint(-5, 5), rng.randint(-6, 6), rng.randint(-4, 4)
    u = pid(kp, ki, kd, e, i, d)
    return _q("pid output", f"A PID controller has Kp={kp}, Ki={ki}, Kd={kd}. The error is {e}, its running integral is {i} and its rate of change is {d}. What is the output?",
              u, 0, f"u = {kp}·{e} + {ki}·{i} + {kd}·{d} = {u}.")


def _rotate(rng):
    x, y, deg = rng.randint(-4, 4), rng.randint(-4, 4), rng.choice([30, 45, 60, 90, 120])
    v = rotate_x(x, y, deg)
    return _q("rotation", f"Rotate the point ({x}, {y}) by {deg}° anticlockwise about the origin. What is the new x? Round to 3 decimals.",
              v, 3, f"x' = x·cos θ - y·sin θ = {x}·cos({deg}°) - {y}·sin({deg}°) = {v:.3f}.")


def _odometry(rng):
    x, v, deg, dt = rng.randint(0, 5), rng.randint(1, 4), rng.choice([0, 30, 45, 60, 90]), rng.choice([0.5, 1, 2])
    nx = x + v * math.cos(math.radians(deg)) * dt
    return _q("dead reckoning", f"A robot at x={x} m drives at {v} m/s with heading {deg}° from the x-axis for {dt} s. What is its new x in metres? Round to 3 decimals.",
              nx, 3, f"x + v·cos θ·dt = {x} + {v}·cos({deg}°)·{dt} = {nx:.3f}.")


def _gear(rng):
    tau, ratio, eff = rng.randint(1, 8), rng.choice([5, 10, 20, 50]), rng.choice([0.8, 0.9])
    out = tau * ratio * eff
    return _q("gear torque", f"A motor gives {tau} N·m through a {ratio}:1 gearbox that is {int(eff * 100)}% efficient. What torque reaches the wheel in N·m? Round to 1 decimal.",
              out, 1, f"{tau} · {ratio} · {eff} = {out:.1f}.")


def _kalman(rng):
    p, r = rng.randint(1, 9), rng.randint(1, 9)
    k = kalman_gain(p, r)
    return _q("kalman gain", f"A one-dimensional Kalman filter has estimate variance {p} and measurement variance {r}. What is the Kalman gain? Round to 3 decimals.",
              k, 3, f"K = P / (P + R) = {p} / ({p} + {r}) = {k:.3f}.")


ROBOTICS = [_fk, _drive_v, _drive_w, _pid, _rotate, _odometry, _gear, _kalman]


def _cost(rng):
    n, price = rng.randint(2, 12), rng.choice([0.05, 0.096, 0.12, 0.2])
    v = monthly_cost(n, price)
    return _q("monthly cost", f"{n} servers run all month at ${price} per hour each. Using {HOURS_PER_MONTH} hours in a month, what is the monthly bill in dollars? Round to 2 decimals.",
              v, 2, f"{n} · {price} · {HOURS_PER_MONTH} = {v:.2f}.")


def _serial(rng):
    parts = [rng.choice([99, 99.5, 99.9, 99.95]) for _ in range(rng.choice([2, 3]))]
    v = series_availability(parts)
    return _q("serial availability", f"A request needs all of these services to work, with availabilities {parts} (%). What is the overall availability in %? Round to 3 decimals.",
              v, 3, f"Multiply: {' × '.join(str(a / 100) for a in parts)} = {v / 100:.5f}, which is {v:.3f}%.")


def _parallel(rng):
    a, n = rng.choice([90, 95, 99, 99.5]), rng.choice([2, 3])
    v = parallel_availability(a, n)
    return _q("parallel availability", f"{n} independent replicas each have {a}% availability and any one is enough. What is the overall availability in %? Round to 4 decimals.",
              v, 4, f"1 - (1 - {a / 100})^{n} = {v / 100:.6f}, which is {v:.4f}%.")


def _downtime(rng):
    a = rng.choice([99, 99.5, 99.9, 99.95, 99.99])
    v = downtime_minutes(a)
    return _q("downtime", f"A service promises {a}% availability. How many minutes of downtime does that allow in a 30-day month? Round to 2 decimals.",
              v, 2, f"(1 - {a / 100}) · {MINUTES_PER_30_DAYS} minutes = {v:.2f}.")


def _transfer(rng):
    gb, mbps = rng.choice([5, 10, 40, 100, 250]), rng.choice([100, 200, 500, 1000])
    v = transfer_seconds(gb, mbps)
    return _q("transfer time", f"How many seconds does it take to upload {gb} GB over a {mbps} Mbps link, with no overhead (1 GB = 8000 megabits)? Round to 1 decimal.",
              v, 1, f"{gb} · 8000 / {mbps} = {v:.1f} s.")


def _scale(rng):
    cap = rng.choice([50, 120, 200, 350])
    rps = rng.randint(2 * cap, 9 * cap) + rng.randint(1, cap - 1)
    n = instances_needed(rps, cap)
    return _q("autoscaling", f"Traffic is {rps} requests per second and one instance handles {cap}. You keep one spare instance. How many instances do you run?",
              n + 1, 0, f"ceil({rps} / {cap}) = {n}, plus one spare = {n + 1}.")


def _little(rng):
    lam, w = rng.choice([20, 50, 120, 400]), rng.choice([0.05, 0.1, 0.25, 0.5])
    v = lam * w
    return _q("littles law", f"A service gets {lam} requests per second and each takes {w} s on average. How many requests are in flight on average? Round to 1 decimal.",
              v, 1, f"L = λ·W = {lam} · {w} = {v:.1f}.")


def _cidr(rng):
    p = rng.choice([16, 20, 22, 24, 26, 28])
    return _q("subnet size", f"A cloud subnet is a /{p} and the provider reserves 5 addresses. How many addresses can you use?",
              subnet_hosts(p), 0, f"2^(32 - {p}) - 5 = {subnet_hosts(p)}.")


CLOUD = [_cost, _serial, _parallel, _downtime, _transfer, _scale, _little, _cidr]

GENERATORS = {"neural": NEURAL, "vision": VISION, "robotics": ROBOTICS, "cloud": CLOUD}
SALT = {"neural": 1, "vision": 2, "robotics": 3, "cloud": 4}


def questions(subject, seed, count, order=()):
    """`count` numeric questions; topics you missed come first, then the rest in a fixed rotation."""
    import random
    rng = random.Random(seed * 7919 + SALT[subject])
    gens = GENERATORS[subject]
    probe = random.Random(0)
    names = [g(probe)["topic"] for g in gens]
    ranked = sorted(range(len(gens)), key=lambda i: order.index(names[i]) if names[i] in order else len(order))
    return [gens[ranked[i % len(gens)]](rng) for i in range(count)]
