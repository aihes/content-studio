#!/usr/bin/env python3
import argparse
import json


ROUTES = {
    "finance": ["dungeon-wisdom", "isometric-systems-city", "knowledge-arena-2.5d"],
    "technology": ["sci-fi-control-room", "isometric-systems-city", "knowledge-arena-2.5d"],
    "procedure": ["idea-runner", "dungeon-wisdom", "knowledge-arena-2.5d"],
    "science": ["realistic-3d-space", "isometric-systems-city", "dungeon-wisdom"],
    "general": ["knowledge-arena-2.5d", "dungeon-wisdom", "isometric-systems-city"],
}


def classify(topic: str) -> str:
    value = topic.lower()
    groups = [
        ("technology", ["ai", "人工智能", "芯片", "gpu", "数据", "网络", "模型", "算力"]),
        ("finance", ["投资", "复利", "股票", "基金", "商业", "公司", "估值", "经济"]),
        ("procedure", ["英语", "语言", "步骤", "流程", "教程", "如何"]),
        ("science", ["物理", "化学", "生物", "工程", "科学", "能源", "电力"]),
    ]
    for category, words in groups:
        if any(word in value for word in words):
            return category
    return "general"


def main() -> int:
    parser = argparse.ArgumentParser(description="Recommend three materially distinct game-video routes for a topic.")
    parser.add_argument("topic")
    args = parser.parse_args()
    category = classify(args.topic)
    print(json.dumps({"topic": args.topic, "category": category, "routes": ROUTES[category]}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
