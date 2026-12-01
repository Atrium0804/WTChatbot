import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import create_agents


def write_json(folder: Path, name: str, data: dict) -> Path:
    path = folder / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def minimal_config() -> dict:
    return {
        "model": "mistral-large-4",
        "completion_args": {"temperature": 0, "top_p": 1},
        "agents": [
            {
                "name": "knwu-agent",
                "description": "KNWU-agent",
                "prompt_files": ["knwu-agent.md"],
                "library": "knwu",
                "websearch": True,
            }
        ],
    }


class LoadConfigTests(unittest.TestCase):
    def test_minimal_config_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = write_json(Path(tmp), "agents_config.json", minimal_config())
            config = create_agents.load_config(path)
            self.assertEqual(config["model"], "mistral-large-4")
            self.assertEqual(config["agents"][0]["name"], "knwu-agent")
            self.assertEqual(config["prompts_folder"], "prompts")

    def test_missing_model_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = minimal_config()
            del data["model"]
            path = write_json(Path(tmp), "agents_config.json", data)
            with self.assertRaises(SystemExit) as ctx:
                create_agents.load_config(path)
            self.assertIn("model", str(ctx.exception))

    def test_agent_missing_prompt_files_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = minimal_config()
            del data["agents"][0]["prompt_files"]
            path = write_json(Path(tmp), "agents_config.json", data)
            with self.assertRaises(SystemExit) as ctx:
                create_agents.load_config(path)
            self.assertIn("prompt_files", str(ctx.exception))

    def test_invalid_json_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "agents_config.json"
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaises(SystemExit):
                create_agents.load_config(path)


class ActivePointerTests(unittest.TestCase):
    """#95: scripts/architectures/active wijst naar de actieve variant."""

    def _dir(self, tmp: str, pointer_text: str, variants=("huidig", "oud")) -> Path:
        d = Path(tmp) / "architectures"
        d.mkdir()
        for v in variants:
            (d / f"{v}.json").write_text("{}", encoding="utf-8")
        (d / "active").write_text(pointer_text, encoding="utf-8")
        return d

    def test_resolves_variant_via_pointer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = self._dir(tmp, "oud\n")
            self.assertEqual(create_agents.active_config_path(d), d / "oud.json")

    def test_missing_pointer_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "architectures"
            d.mkdir()
            with self.assertRaises(SystemExit) as ctx:
                create_agents.active_config_path(d)
            self.assertIn("active-pointer", str(ctx.exception))

    def test_empty_pointer_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = self._dir(tmp, "  \n")
            with self.assertRaises(SystemExit) as ctx:
                create_agents.active_config_path(d)
            self.assertIn("leeg", str(ctx.exception))

    def test_dangling_pointer_lists_available_variants(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = self._dir(tmp, "bestaat-niet")
            with self.assertRaises(SystemExit) as ctx:
                create_agents.active_config_path(d)
            self.assertIn("bestaat-niet", str(ctx.exception))
            self.assertIn("huidig", str(ctx.exception))

    def test_productie_pointer_is_huidig_en_laadt(self) -> None:
        path = create_agents.default_config_path()
        self.assertEqual(path, create_agents.ARCHITECTURES_DIR / "huidig.json")
        config = create_agents.load_config(path)
        # prompts_folder is relatief t.o.v. de variant (scripts/architectures/)
        self.assertEqual(config["prompts_folder"], "../prompts")
        names = {a["name"] for a in config["agents"]}
        self.assertEqual(
            names,
            {"router-agent", "knwu-agent", "regio-agent", "club-agent", "archief-agent", "verzet-agent"},
        )


class BuildToolsTests(unittest.TestCase):
    def test_library_and_websearch_produce_expected_tools(self) -> None:
        agent = {"name": "knwu-agent", "library": "knwu", "websearch": True}
        tools = create_agents.build_tools(agent, {"knwu": "lib-knwu-1"})

        self.assertEqual(
            tools,
            [
                {"type": "document_library", "library_ids": ["lib-knwu-1"]},
                {"type": "web_search"},
            ],
        )

    def test_websearch_tool_has_no_tool_configuration(self) -> None:
        # docs/how-to/stel-websearch-allowlist-in.md: tool_configuration.include breekt de
        # web_search-tool in mistralai 3.6.0 — de org-level web-filters regelen de scope.
        agent = {"name": "club-agent", "websearch": True}
        tools = create_agents.build_tools(agent, {})
        self.assertEqual(tools, [{"type": "web_search"}])
        self.assertNotIn("tool_configuration", tools[0])

    def test_no_library_no_websearch_gives_empty_list(self) -> None:
        agent = {"name": "router-agent"}
        self.assertEqual(create_agents.build_tools(agent, {}), [])

    def test_function_tool_gets_app_schema(self) -> None:
        agent = {"name": "verzet-agent", "function_tools": ["bereken_verzet"]}
        tools = create_agents.build_tools(agent, {})
        self.assertEqual(len(tools), 1)
        self.assertEqual(tools[0]["type"], "function")
        self.assertEqual(tools[0]["function"]["name"], "bereken_verzet")

    def test_unknown_function_tool_raises(self) -> None:
        agent = {"name": "verzet-agent", "function_tools": ["bestaat-niet"]}
        with self.assertRaises(ValueError):
            create_agents.build_tools(agent, {})

    def test_missing_library_raises_with_sync_hint(self) -> None:
        agent = {"name": "knwu-agent", "library": "knwu", "websearch": False}
        with self.assertRaises(ValueError) as ctx:
            create_agents.build_tools(agent, {})
        self.assertIn("sync_libraries.py --apply", str(ctx.exception))


class LoadPromptTests(unittest.TestCase):
    def test_concatenates_prompt_files_in_order(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "_shared.md").write_text("GEDEELDE KERN", encoding="utf-8")
            (folder / "knwu-agent.md").write_text("KNWU ADDENDUM", encoding="utf-8")
            agent = {"name": "knwu-agent", "prompt_files": ["_shared.md", "knwu-agent.md"]}
            prompt = create_agents.load_prompt(folder, agent)
            self.assertEqual(prompt, "GEDEELDE KERN\n\nKNWU ADDENDUM")

    def test_missing_prompt_file_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            agent = {"name": "x", "prompt_files": ["bestaat-niet.md"]}
            with self.assertRaises(SystemExit) as ctx:
                create_agents.load_prompt(Path(tmp), agent)
            self.assertIn("bestaat-niet.md", str(ctx.exception))


def make_client(remote_agents=(), remote_libraries=()) -> MagicMock:
    client = MagicMock()
    client.beta.libraries.list.return_value = SimpleNamespace(
        data=list(remote_libraries), next_page_token=None
    )
    first_page = SimpleNamespace(
        result=SimpleNamespace(data=list(remote_agents)), next=lambda: None
    )
    client.beta.agents.list_pages.return_value = first_page
    client.beta.agents.create.side_effect = (
        lambda **kwargs: SimpleNamespace(id=f"agent-{kwargs['name']}", name=kwargs["name"])
    )
    client.beta.agents.update.side_effect = (
        lambda agent_id, **kwargs: SimpleNamespace(id=agent_id, name=kwargs.get("name"))
    )
    return client


def make_lib(name: str, lib_id: str) -> SimpleNamespace:
    return SimpleNamespace(id=lib_id, name=name)


def make_agent(name: str, agent_id: str) -> SimpleNamespace:
    return SimpleNamespace(id=agent_id, name=name)


class RunCreateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        prompts = self.root / "prompts"
        prompts.mkdir()
        (prompts / "_shared.md").write_text("GEDEELDE KERN", encoding="utf-8")
        (prompts / "knwu-agent.md").write_text("KNWU ADDENDUM", encoding="utf-8")
        (prompts / "router-agent.md").write_text("ROUTERPROMPT", encoding="utf-8")

    def make_config(self, agents: list[dict]) -> Path:
        config = {
            "model": "mistral-large-4",
            "completion_args": {"temperature": 0, "top_p": 1},
            "prompts_folder": "prompts",
            "agents": agents,
        }
        return write_json(self.root, "agents_config.json", config)

    def knwu_agent(self) -> dict:
        return {
            "name": "knwu-agent",
            "description": "KNWU-agent",
            "prompt_files": ["_shared.md", "knwu-agent.md"],
            "library": "knwu",
            "websearch": True,
        }

    def router_agent(self) -> dict:
        return {
            "name": "router-agent",
            "description": "Router-agent",
            "prompt_files": ["router-agent.md"],
            "handoffs": ["knwu-agent"],
        }

    def empty_report(self) -> create_agents.AgentReport:
        return {"created": [], "updated": [], "errors": [], "agent_ids": {}}

    def test_dry_run_makes_no_mutations(self) -> None:
        config_path = self.make_config([self.knwu_agent(), self.router_agent()])
        client = make_client(remote_libraries=[make_lib("knwu", "lib-knwu-1")])
        report = self.empty_report()

        rc = create_agents.run_create(
            client, create_agents.load_config(config_path), apply=False, report=report, config_path=config_path
        )

        self.assertEqual(rc, 0)
        client.beta.agents.create.assert_not_called()
        client.beta.agents.update.assert_not_called()
        self.assertEqual(sorted(report["created"]), ["knwu-agent", "router-agent"])
        self.assertEqual(report["errors"], [])

    def test_apply_creates_agents_and_resolves_handoffs_to_ids(self) -> None:
        config_path = self.make_config([self.knwu_agent(), self.router_agent()])
        client = make_client(remote_libraries=[make_lib("knwu", "lib-knwu-1")])
        report = self.empty_report()

        rc = create_agents.run_create(
            client, create_agents.load_config(config_path), apply=True, report=report, config_path=config_path
        )

        self.assertEqual(rc, 0)
        self.assertEqual(report["created"], ["knwu-agent", "router-agent"])
        self.assertEqual(report["errors"], [])

        knwu_call = client.beta.agents.create.call_args_list[0].kwargs
        self.assertEqual(knwu_call["model"], "mistral-large-4")
        self.assertEqual(knwu_call["name"], "knwu-agent")
        self.assertEqual(
            knwu_call["tools"],
            [{"type": "document_library", "library_ids": ["lib-knwu-1"]}, {"type": "web_search"}],
        )
        self.assertEqual(knwu_call["completion_args"], {"temperature": 0, "top_p": 1})
        self.assertEqual(knwu_call["instructions"], "GEDEELDE KERN\n\nKNWU ADDENDUM")
        self.assertNotIn("handoffs", knwu_call)

        router_call = client.beta.agents.create.call_args_list[1].kwargs
        self.assertEqual(router_call["name"], "router-agent")
        self.assertEqual(router_call["tools"], [])
        self.assertEqual(router_call["handoffs"], ["agent-knwu-agent"])

    def test_apply_updates_existing_agent_instead_of_creating(self) -> None:
        config_path = self.make_config([self.knwu_agent()])
        client = make_client(
            remote_agents=[make_agent("knwu-agent", "agent-old-1")],
            remote_libraries=[make_lib("knwu", "lib-knwu-1")],
        )
        report = self.empty_report()

        rc = create_agents.run_create(
            client, create_agents.load_config(config_path), apply=True, report=report, config_path=config_path
        )

        self.assertEqual(rc, 0)
        client.beta.agents.create.assert_not_called()
        client.beta.agents.update.assert_called_once()
        self.assertEqual(client.beta.agents.update.call_args.kwargs["agent_id"], "agent-old-1")
        self.assertEqual(report["updated"], ["knwu-agent"])
        self.assertEqual(report["agent_ids"]["knwu-agent"], "agent-old-1")

    def test_missing_library_is_error_and_skips_agent(self) -> None:
        config_path = self.make_config([self.knwu_agent()])
        client = make_client(remote_libraries=[])
        report = self.empty_report()

        rc = create_agents.run_create(
            client, create_agents.load_config(config_path), apply=True, report=report, config_path=config_path
        )

        self.assertEqual(rc, 1)
        self.assertEqual(len(report["errors"]), 1)
        self.assertIn("sync_libraries.py --apply", report["errors"][0])
        client.beta.agents.create.assert_not_called()

    def test_env_var_names_match_app_and_eval_convention(self) -> None:
        # app/config.py leest MISTRAL_AGENT_ID (router); eval/run_eval.py leest
        # MISTRAL_AGENT_ID_<CATEGORIE> per evalset-categorie (knwu/regio/club).
        self.assertEqual(create_agents.env_var_for("router-agent"), "MISTRAL_AGENT_ID")
        self.assertEqual(create_agents.env_var_for("knwu-agent"), "MISTRAL_AGENT_ID_KNWU")
        self.assertEqual(create_agents.env_var_for("archief-agent"), "MISTRAL_AGENT_ID_ARCHIEF")

    def test_handoff_keten_wordt_opgelost_ongeacht_volgorde_in_config(self) -> None:
        # router -> regio -> knwu: de regio-agent heeft zelf ook een handoff.
        (self.root / "prompts" / "regio-agent.md").write_text("REGIO ADDENDUM", encoding="utf-8")
        regio = {
            "name": "regio-agent",
            "description": "Regio-agent",
            "prompt_files": ["_shared.md", "regio-agent.md"],
            "handoffs": ["knwu-agent"],
        }
        router = self.router_agent()
        router["handoffs"] = ["regio-agent"]
        config_path = self.make_config([router, regio, self.knwu_agent()])
        client = make_client(remote_libraries=[make_lib("knwu", "lib-knwu-1")])
        report = self.empty_report()

        rc = create_agents.run_create(
            client, create_agents.load_config(config_path), apply=True, report=report, config_path=config_path
        )

        self.assertEqual(report["errors"], [])
        self.assertEqual(rc, 0)
        calls = {c.kwargs["name"]: c.kwargs for c in client.beta.agents.create.call_args_list}
        self.assertEqual(calls["regio-agent"]["handoffs"], ["agent-knwu-agent"])
        self.assertEqual(calls["router-agent"]["handoffs"], ["agent-regio-agent"])

    def test_handoff_cyclus_wordt_in_tweede_pass_gezet(self) -> None:
        # knwu <-> regio: bij verse creatie bestaat geen van beide eerst.
        (self.root / "prompts" / "regio-agent.md").write_text("REGIO ADDENDUM", encoding="utf-8")
        regio = {
            "name": "regio-agent",
            "description": "Regio-agent",
            "prompt_files": ["_shared.md", "regio-agent.md"],
            "handoffs": ["knwu-agent"],
        }
        knwu = self.knwu_agent()
        knwu["handoffs"] = ["regio-agent"]
        config_path = self.make_config([knwu, regio])
        client = make_client(remote_libraries=[make_lib("knwu", "lib-knwu-1")])
        report = self.empty_report()

        rc = create_agents.run_create(
            client, create_agents.load_config(config_path), apply=True, report=report, config_path=config_path
        )

        self.assertEqual(report["errors"], [])
        self.assertEqual(rc, 0)
        updates = {c.kwargs["agent_id"]: c.kwargs for c in client.beta.agents.update.call_args_list}
        self.assertEqual(updates["agent-knwu-agent"]["handoffs"], ["agent-regio-agent"])
        creates = {c.kwargs["name"]: c.kwargs for c in client.beta.agents.create.call_args_list}
        self.assertEqual(creates["regio-agent"]["handoffs"], ["agent-knwu-agent"])

    def test_unknown_handoff_target_is_error(self) -> None:
        router = self.router_agent()
        router["handoffs"] = ["bestaat-niet"]
        config_path = self.make_config([router])
        client = make_client()
        report = self.empty_report()

        rc = create_agents.run_create(
            client, create_agents.load_config(config_path), apply=True, report=report, config_path=config_path
        )

        self.assertEqual(rc, 1)
        self.assertTrue(any("bestaat-niet" in e for e in report["errors"]))
        client.beta.agents.create.assert_not_called()

    def test_per_agent_model_override_lands_in_payload(self) -> None:
        # #83: een agent met "model" in de config krijgt die in de payload;
        # agents zonder override houden de globale default.
        router = self.router_agent()
        router["model"] = "mistral-medium-latest"
        config_path = self.make_config([self.knwu_agent(), router])
        client = make_client(remote_libraries=[make_lib("knwu", "lib-knwu-1")])
        report = self.empty_report()

        rc = create_agents.run_create(
            client, create_agents.load_config(config_path), apply=True, report=report, config_path=config_path
        )

        self.assertEqual(rc, 0, report["errors"])
        calls = {c.kwargs["name"]: c.kwargs for c in client.beta.agents.create.call_args_list}
        # knwu-agent heeft geen override -> globale default
        self.assertEqual(calls["knwu-agent"]["model"], "mistral-large-4")
        # router-agent heeft een override -> die wint
        self.assertEqual(calls["router-agent"]["model"], "mistral-medium-latest")

    def test_per_agent_completion_args_merge_over_global(self) -> None:
        # #144: mistral-small kent alleen reasoning_effort none/high; de router
        # overschrijft daarom één sleutel, de rest van de globale args blijft.
        router = self.router_agent()
        router["completion_args"] = {"reasoning_effort": "none"}
        config_path = self.make_config([self.knwu_agent(), router])
        client = make_client(remote_libraries=[make_lib("knwu", "lib-knwu-1")])
        report = self.empty_report()

        rc = create_agents.run_create(
            client, create_agents.load_config(config_path), apply=True, report=report, config_path=config_path
        )

        self.assertEqual(rc, 0, report["errors"])
        calls = {c.kwargs["name"]: c.kwargs for c in client.beta.agents.create.call_args_list}
        self.assertEqual(calls["knwu-agent"]["completion_args"], {"temperature": 0, "top_p": 1})
        self.assertEqual(
            calls["router-agent"]["completion_args"],
            {"temperature": 0, "top_p": 1, "reasoning_effort": "none"},
        )

    def test_load_config_rejects_non_dict_per_agent_completion_args(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = minimal_config()
            data["agents"][0]["completion_args"] = "none"
            path = write_json(Path(tmp), "agents_config.json", data)
            with self.assertRaises(SystemExit) as ctx:
                create_agents.load_config(path)
            self.assertIn("completion_args", str(ctx.exception))

    def test_load_config_rejects_non_string_per_agent_model(self) -> None:
        # #83: een per-agent model dat geen string is, wordt afgekeurd
        with tempfile.TemporaryDirectory() as tmp:
            data = minimal_config()
            data["agents"][0]["model"] = 123
            path = write_json(Path(tmp), "agents_config.json", data)
            with self.assertRaises(SystemExit) as ctx:
                create_agents.load_config(path)
            self.assertIn("model", str(ctx.exception))

    def test_per_agent_reasoning_effort_lands_in_completion_args(self) -> None:
        router = self.router_agent()
        router["reasoning_effort"] = "medium"
        config_path = self.make_config([self.knwu_agent(), router])
        client = make_client(remote_libraries=[make_lib("knwu", "lib-knwu-1")])
        report = self.empty_report()

        rc = create_agents.run_create(
            client, create_agents.load_config(config_path), apply=True, report=report, config_path=config_path
        )

        self.assertEqual(rc, 0, report["errors"])
        calls = {c.kwargs["name"]: c.kwargs for c in client.beta.agents.create.call_args_list}
        self.assertEqual(calls["knwu-agent"]["completion_args"], {"temperature": 0, "top_p": 1})
        self.assertEqual(
            calls["router-agent"]["completion_args"],
            {"temperature": 0, "top_p": 1, "reasoning_effort": "medium"},
        )

    def test_load_config_rejects_unknown_reasoning_effort(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = minimal_config()
            data["agents"][0]["reasoning_effort"] = "extreme"
            path = write_json(Path(tmp), "agents_config.json", data)
            with self.assertRaises(SystemExit) as ctx:
                create_agents.load_config(path)
            self.assertIn("reasoning_effort", str(ctx.exception))

    def test_productie_config_router_agent_heeft_kleiner_model(self) -> None:
        # #83/#88: in de productieconfig staat de router-agent op een kleiner model,
        # de content-agents (knwu/regio/club/archief) op de default.
        config = create_agents.load_config(create_agents.default_config_path())
        agents = {a["name"]: a for a in config["agents"]}
        self.assertEqual(agents["router-agent"].get("model"), "mistral-small-latest")
        for name in ("knwu-agent", "regio-agent", "club-agent", "archief-agent"):
            self.assertNotIn("model", agents[name], name)


class ProductieConfigTests(unittest.TestCase):
    """De echte actieve variant (via architectures/active) + prompts, met een fake client."""

    def test_club_agent_zet_licentievragen_door_naar_knwu_agent(self) -> None:
        config_path = create_agents.default_config_path()
        client = make_client(
            remote_libraries=[make_lib(n, f"lib-{n}") for n in ("knwu", "regio", "club", "archive")]
        )
        report: create_agents.AgentReport = {"created": [], "updated": [], "errors": [], "agent_ids": {}}

        with redirect_stdout(io.StringIO()):
            rc = create_agents.run_create(
                client, create_agents.load_config(config_path), apply=True, report=report, config_path=config_path
            )

        self.assertEqual(rc, 0, report["errors"])
        calls = {c.kwargs["name"]: c.kwargs for c in client.beta.agents.create.call_args_list}
        self.assertEqual(calls["club-agent"]["handoffs"], ["agent-knwu-agent", "agent-regio-agent", "agent-verzet-agent"])

    def test_knwu_agent_kan_doorverwijzen_na_onderwerpwissel(self) -> None:
        # Bug: na een KNWU-handoff blijft de conversatie bij de knwu-agent
        # (sticky); "hoe laat start de zmc?" kreeg "geen informatie in mijn bronnen".
        config_path = create_agents.default_config_path()
        client = make_client(
            remote_libraries=[make_lib(n, f"lib-{n}") for n in ("knwu", "regio", "club", "archive")]
        )
        report: create_agents.AgentReport = {"created": [], "updated": [], "errors": [], "agent_ids": {}}

        with redirect_stdout(io.StringIO()):
            rc = create_agents.run_create(
                client, create_agents.load_config(config_path), apply=True, report=report, config_path=config_path
            )

        self.assertEqual(rc, 0, report["errors"])
        updates = {c.kwargs["agent_id"]: c.kwargs for c in client.beta.agents.update.call_args_list}
        creates = {c.kwargs["name"]: c.kwargs for c in client.beta.agents.create.call_args_list}
        # handoffs zitten bij create óf in de deferred-cycle-update; merge tot eindstaat
        final_handoffs = {name: c.get("handoffs") for name, c in creates.items()}
        for agent_id, c in updates.items():
            if "handoffs" in c:
                final_handoffs[agent_id.removeprefix("agent-")] = c["handoffs"]
        # #88: geen return-handoff naar de router; experts handoffen direct naar elkaar
        self.assertEqual(
            final_handoffs["knwu-agent"], ["agent-regio-agent", "agent-club-agent", "agent-verzet-agent"]
        )
        self.assertEqual(
            final_handoffs["club-agent"], ["agent-knwu-agent", "agent-regio-agent", "agent-verzet-agent"]
        )
        self.assertEqual(
            final_handoffs["regio-agent"], ["agent-knwu-agent", "agent-club-agent", "agent-verzet-agent"]
        )
        self.assertEqual(
            final_handoffs["router-agent"],
            ["agent-knwu-agent", "agent-regio-agent", "agent-club-agent", "agent-verzet-agent"],
        )
        verzet = creates["verzet-agent"]
        self.assertEqual([t["type"] for t in verzet["tools"]], ["function"])
        self.assertNotIn("handoffs", verzet)
        for name in ("knwu-agent", "regio-agent", "club-agent"):
            prompt = " ".join(creates[name]["instructions"].split())
            self.assertNotIn("router-agent", prompt)
            self.assertIn("direct handoff naar", prompt)
        router_prompt = " ".join(creates["router-agent"]["instructions"].split())
        self.assertIn("voordeur", router_prompt)
        self.assertIn("ZMC", router_prompt)
        self.assertIn("handoff naar de club-agent", router_prompt)

    def test_knwu_agent_noemt_verzet_in_scope(self) -> None:
        # reviewronde 1 item 2: "met welk verzet moet ik rijden?" werd door de
        # knwu-agent afgewezen als buiten scope. Verzet valt wél onder KNWU
        # (Titel 20 art. 20.1.007), dus de prompt moet het expliciet noemen.
        prompts_dir = create_agents.SCRIPT_DIR / "prompts"
        prompt = (prompts_dir / "knwu-agent.md").read_text(encoding="utf-8")
        self.assertIn("verzet", prompt.lower())
        self.assertIn("20.1.007", prompt)

    def test_knwu_agent_verwijst_voor_tarieven_en_verzekeringen_naar_kenniscentrum(self) -> None:
        # Tarieven (PDF) en verzekeringen staan niet in de library. Tarieven:
        # verwijzen naar de tarievenpagina; verzekeringen: direct websearch.
        prompts_dir = create_agents.SCRIPT_DIR / "prompts"
        prompt = (prompts_dir / "knwu-agent.md").read_text(encoding="utf-8")
        self.assertIn("Tarieven-KNWU", prompt)
        self.assertIn("kenniscentrum.knwu.nl/verzekeringen", prompt)

    def test_shared_schrijft_dagen_voluit(self) -> None:
        # eval run 5: "di-vr" in de prompt liet de agent de dagen afkorten
        # ("di-vr" i.p.v. "dinsdag"/"vrijdag" in het antwoord).
        prompts_dir = create_agents.SCRIPT_DIR / "prompts"
        prompt = (prompts_dir / "_shared.md").read_text(encoding="utf-8")
        self.assertNotIn("di-vr 8.30", prompt)
        # De prompt mag de zin over regels heen breken (markdown-reflow).
        self.assertIn("dinsdag tot en met vrijdag", " ".join(prompt.lower().split()))

    def test_shared_noemt_artikelnummer_bij_regelvragen(self) -> None:
        # eval run 5: categorie-antwoorden misten "artikel 20.0.004"; de
        # NK-dispensatieregel (art. 20.0.005) staat sinds de promptcompactie
        # alleen nog als artikelverwijzing in _shared.md.
        prompts_dir = create_agents.SCRIPT_DIR / "prompts"
        prompt = (prompts_dir / "_shared.md").read_text(encoding="utf-8")
        self.assertIn("20.0.004", prompt)
        self.assertIn("20.0.005", prompt)

    def test_doorverwijzing_gaat_naar_trainer_niet_clubsecretariaat(self) -> None:
        # Doorverwijzen bij ontbrekend antwoord of out-of-scope gaat naar de
        # trainer; de bot verwijst niet meer naar het clubsecretariaat.
        prompts_dir = create_agents.SCRIPT_DIR / "prompts"
        for name in ("_shared.md", "club-agent.md"):
            prompt = (prompts_dir / name).read_text(encoding="utf-8").lower()
            self.assertNotIn("clubsecretariaat", prompt, name)
            self.assertIn("trainer", prompt, name)

    def test_regio_agent_b1_fallback_en_nk_handoff(self) -> None:
        # eval run 5: bij B1 geen websearch-fallback op knwumidden.nl gedaan;
        # NK-/KNWU-regio-vragen uit de Regio-library beantwoord in plaats van
        # handoff naar de knwu-agent.
        prompts_dir = create_agents.SCRIPT_DIR / "prompts"
        prompt = (prompts_dir / "regio-agent.md").read_text(encoding="utf-8").lower()
        self.assertIn("b1", prompt)
        self.assertIn("knwumidden.nl", prompt)
        self.assertIn("nk", prompt)

    def test_shared_batcht_document_library_calls_parallel(self) -> None:
        # #81: alle document_library-opvragingen in één parallelle batch,
        # max 2 retrievingsrondes, geen tussentekst.
        prompts_dir = create_agents.SCRIPT_DIR / "prompts"
        prompt = (prompts_dir / "_shared.md").read_text(encoding="utf-8").lower()
        self.assertIn("parallelle batch", prompt)
        self.assertIn("meerdere tool-calls", prompt)
        self.assertIn("maximaal 2 retrievingsrondes", prompt)
        self.assertIn("tussendoor", prompt)

    def test_knwu_agent_noemt_expliciete_hoofdstukken_bij_nk_vragen(self) -> None:
        # #81: bij NK/deelnamerechten-vragen de waarschijnlijke hoofdstukken
        # expliciet noemen in de eerste batch.
        prompts_dir = create_agents.SCRIPT_DIR / "prompts"
        prompt = (prompts_dir / "knwu-agent.md").read_text(encoding="utf-8")
        self.assertIn("Hoofdstuk 1 - WEDSTRIJDEN, ALGEMEEN.md", prompt)
        self.assertIn("2. WEGWIELRENNEN.md", prompt)


if __name__ == "__main__":
    unittest.main()
