import { resample } from "./stats.js";

onmessage = ({ data }) => postMessage({ id: data.id, result: resample(data.net, data.options) });
