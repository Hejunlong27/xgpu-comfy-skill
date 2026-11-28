"""把 ComfyUI UI 格式工作流转成 API 格式 prompt。

用法: python scripts/ui2api.py <ui_workflow.json> <object_info.json> <out_prompt.json>
"""
import json
import sys

LINK_TYPES = {
    "MODEL", "CLIP", "VAE", "LATENT", "IMAGE", "MASK", "CONDITIONING",
    "SIGMAS", "NOISE", "GUIDER", "SAMPLER", "SAMPLER_CUSTOM", "CONTROL_NET",
    "STYLE_MODEL", "CLIP_VISION", "CLIP_VISION_OUTPUT", "UPSCALE_MODEL",
    "AUDIO", "COMFY_AUTOGROW_V3", "VIDEO", "TAESD", "VOXEL", "SVG",
    "PHOTOMAKER", "GLIGEN", "INSIGHTFACE", "IPADAPTER", "COSMOS_CONDITIONING",
    "VHS_BatchManager", "RESOLUTION_PREVIEW", "IMAGEUPLOAD", "MASK_PREVIEW",
    "WEBCAM", "LATENT_UPSCALE_MODEL",
}


def widget_names(schema):
    out = []
    for sect in ("required", "optional"):
        for name, spec in (schema["input"].get(sect) or {}).items():
            typ = spec[0] if isinstance(spec, list) else spec
            if isinstance(typ, list):
                out.append((name, "COMBO", spec))
            elif typ in LINK_TYPES:
                continue
            else:
                out.append((name, typ, spec))
    return out


def main():
    wf_path, oi_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    wf = json.load(open(wf_path, encoding="utf-8"))
    oi = json.load(open(oi_path, encoding="utf-8"))
    nodes = {n["id"]: n for n in wf["nodes"]}
    reroutes = {i for i, n in nodes.items() if n["type"] == "Reroute"}
    links = {l[0]: l for l in wf["links"]}
    prompt, problems = {}, []

    def resolve(lid):
        seen = 0
        cur = links.get(lid)
        while cur and cur[1] in reroutes and seen < 32:
            rn = nodes[cur[1]]
            rin = rn.get("inputs") or []
            if not rin or rin[0].get("link") is None:
                return None
            cur = links.get(rin[0]["link"])
            seen += 1
        return cur

    for nid, n in nodes.items():
        t = n["type"]
        if t in ("MarkdownNote", "Note", "Reroute"):
            continue
        schema = oi.get(t)
        if not schema:
            problems.append(f"node {nid} type {t} 未注册")
            continue
        inputs = {}
        for i in n.get("inputs") or []:
            lid = i.get("link")
            if lid is None:
                continue
            L = resolve(lid)
            if not L:
                continue
            inputs[i["name"]] = [str(L[1]), L[2]]

        wv = n.get("widgets_values")
        names = widget_names(schema)
        if isinstance(wv, dict):
            valid = {x[0] for x in names}
            for k, v in wv.items():
                if k in valid and k not in inputs:
                    inputs[k] = v
        elif isinstance(wv, list):
            for idx, (name, typ, spec) in enumerate(names):
                if idx >= len(wv):
                    break
                if name in inputs:
                    continue
                inputs[name] = wv[idx]

        for name, spec in (schema["input"].get("required") or {}).items():
            if name in inputs:
                continue
            typ = spec[0] if isinstance(spec, list) else spec
            if isinstance(typ, list) or typ in LINK_TYPES:
                continue
            meta = spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}
            if "default" in meta:
                inputs[name] = meta["default"]
            else:
                problems.append(f"node {nid} {t}: 缺 required 控件 {name}")

        prompt[str(nid)] = {"class_type": t, "inputs": inputs,
                            "_meta": {"title": n.get("title") or t}}

    for p in problems:
        print("!", p)
    json.dump(prompt, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("nodes converted:", len(prompt))


if __name__ == "__main__":
    main()
