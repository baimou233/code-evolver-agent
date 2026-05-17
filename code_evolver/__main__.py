"""CLI entry point for CodeEvolver Agent."""

import os
import sys

import click
from rich.console import Console

from code_evolver.config import load_config
from code_evolver.orchestrator import Orchestrator

console = Console()


@click.group()
@click.option("--config", "-c", default="config.yaml", help="Config file path")
@click.pass_context
def cli(ctx, config):
    """CodeEvolver - Multi-Agent code evolution and tech debt governance."""
    ctx.ensure_object(dict)
    ctx.obj["config"] = load_config(config)


@cli.command()
@click.option("--repo", "-r", required=True, help="Repository path to analyze")
@click.option("--dry-run", is_flag=True, help="Analyze only, do not create PRs")
@click.pass_context
def run(ctx, repo, dry_run):
    """Run the full code evolution pipeline."""
    config = ctx.obj["config"]
    orchestrator = Orchestrator(config)

    console.print(f"[bold green]CodeEvolver Agent[/] starting on [cyan]{repo}[/]")
    if dry_run:
        console.print("[yellow]Dry-run mode: no PRs will be created[/]")

    result = orchestrator.run(repo_path=repo, dry_run=dry_run)

    console.print(f"\n[bold]Results:[/]")
    console.print(f"  Tasks generated: {result.tasks_count}")
    console.print(f"  Issues found:    {result.issues_count}")
    console.print(f"  PRs created:     {result.prs_count}")
    console.print(f"  Token used:      {result.token_usage:,}")


@cli.command()
@click.option("--repo", "-r", required=True, help="Repository path to analyze")
@click.option("--report", "-o", default="report.json", help="Report output path")
@click.pass_context
def analyze(ctx, repo, report):
    """Analyze repository health without making changes."""
    import json

    config = ctx.obj["config"]
    orchestrator = Orchestrator(config)

    console.print(f"[bold green]Analyzing[/] [cyan]{repo}[/]...")
    result = orchestrator.analyze(repo_path=repo)

    with open(report, "w") as f:
        json.dump(result.to_dict(), f, indent=2, ensure_ascii=False)

    console.print(f"[green]Report saved to {report}[/]")
    console.print(f"  Health score: {result.health_score:.1f}/100")
    console.print(f"  Issues:       {result.issues_count}")


@cli.command()
@click.option("--repo", "-r", required=True, help="Repository path")
@click.pass_context
def index(ctx, repo):
    """Build / rebuild the vector index for a repository."""
    config = ctx.obj["config"]
    orchestrator = Orchestrator(config)

    console.print(f"[bold green]Indexing[/] [cyan]{repo}[/]...")
    stats = orchestrator.build_index(repo_path=repo)

    console.print(f"  Files indexed:  {stats.files_indexed}")
    console.print(f"  Chunks created: {stats.chunks_created}")


if __name__ == "__main__":
    cli()
