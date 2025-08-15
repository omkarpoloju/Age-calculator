#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
advanced_generator_agent.py

A complete Python agent script that generates a web project structure from templates.

This script runs entirely locally without any external paid services or APIs.
It uses standard Python libraries and can be extended with Flask for a web UI.

Features:
- Lets the user pick between stacks: static, node, php-mysql, and flask.
- Reads file templates from a `templates/prompts.json` file.
- Asks the user for project details via a command-line interface (CLI).
- Displays a planned file hierarchy with content previews before writing files.
- Asks for user confirmation before proceeding.
- Writes project files into `generated_sites/<project_slug>/`.
- Fills `{{bracket}}` placeholders using a simple, built-in templating function.
- Generates a ZIP archive of the entire project.
- Prints the final project and ZIP paths.

How to Run:
1. Make sure you have Python 3 installed.
2. Create a directory named `templates`.
3. Inside `templates`, create a file named `prompts.json` with the template content.
   (An example `prompts.json` is provided separately).
4. Run the script from your terminal:
   python advanced_generator_agent.py
"""

import json
import os
import re
import shutil
import zipfile
from typing import Dict, Any, List

# --- Configuration ---
TEMPLATES_FILE_PATH = "templates/prompts.json"
GENERATED_SITES_DIR = "generated_sites"

# --- Core Functions ---

def load_templates(file_path: str) -> Dict[str, Any]:
    """
    Loads the project templates from the specified JSON file.

    Args:
        file_path (str): The path to the prompts.json file.

    Returns:
        Dict[str, Any]: A dictionary containing the loaded templates.

    Raises:
        FileNotFoundError: If the template file cannot be found.
        json.JSONDecodeError: If the file is not valid JSON.
    """
    print(f"Attempting to load templates from: {file_path}")
    if not os.path.exists(file_path):
        print(f"Error: Template file not found at '{file_path}'.")
        print("Please create the file with the required JSON structure.")
        raise FileNotFoundError(f"Template file not found: {file_path}")

    with open(file_path, 'r', encoding='utf-8') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError as e:
            print(f"Error: Invalid JSON in '{file_path}'. Please check the file syntax.")
            raise e

def simple_template(content: str, context: Dict[str, Any]) -> str:
    """
    A basic templating function to replace {{key}} placeholders.
    It does not support complex logic, loops, or filters.

    Args:
        content (str): The template string with placeholders.
        context (Dict[str, Any]): A dictionary of keys and their replacement values.

    Returns:
        str: The content with placeholders replaced.
    """
    for key, value in context.items():
        placeholder = f"{{{{{key}}}}}"
        content = content.replace(placeholder, str(value))
    return content

def create_slug(project_name: str) -> str:
    """
    Generates a URL-friendly slug from a project name.

    Args:
        project_name (str): The name of the project.

    Returns:
        str: A lowercase, hyphenated slug.
    """
    slug = project_name.lower()
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)  # Remove non-alphanumeric chars
    slug = re.sub(r'[\s-]+', '-', slug).strip('-') # Replace spaces/hyphens with a single hyphen
    return slug

def build_dynamic_context(context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Builds dynamic HTML content like navigation links and feature sections
    based on user input, and adds it to the context.
    """
    # Build navigation links from the 'pages' list
    pages = context.get('pages', [])
    nav_links_html = ""
    for page in pages:
        # Create a simple file name, e.g., 'about.html' or 'index.html'
        href = f"{page.lower().replace(' ', '_')}.html" if page.lower() != 'home' else 'index.html'
        nav_links_html += f'        <li><a href="{href}">{page.capitalize()}</a></li>\n'
    context['pages_nav_links'] = nav_links_html.strip()

    # Build optional feature sections
    context['gallery_section'] = ''
    if context.get('feature_gallery'):
        context['gallery_section'] = '\n<section class="gallery">\n<h3>Our Gallery</h3>\n<p>A showcase of our finest work.</p>\n</section>\n'

    context['pricing_section'] = ''
    if context.get('feature_pricing'):
        context['pricing_section'] = '\n<section class="pricing">\n<h3>Our Pricing</h3>\n<p>Flexible plans for every need.</p>\n</section>\n'

    context['testimonials_section'] = ''
    if context.get('feature_testimonials'):
        context['testimonials_section'] = '\n<section class="testimonials">\n<h3>What Our Clients Say</h3>\n<p>"They are the best!" - A Happy Client</p>\n</section>\n'

    return context


def generate_file_tree(
    stack_templates: Dict[str, str],
    context: Dict[str, Any]
) -> Dict[str, str]:
    """
    Generates an in-memory file tree with templated content.

    Args:
        stack_templates (Dict[str, str]): The file templates for the chosen stack.
        context (Dict[str, Any]): The user-provided data for templating.

    Returns:
        Dict[str, str]: A dictionary mapping file paths to their final content.
    """
    file_tree = {}
    for file_path, template_content in stack_templates.items():
        final_content = simple_template(template_content, context)
        file_tree[file_path] = final_content
    return file_tree

def print_hierarchy(project_slug: str, file_tree: Dict[str, str]):
    """
    Displays the planned file hierarchy in a tree-like format.

    Args:
        project_slug (str): The slug of the project, used as the root directory name.
        file_tree (Dict[str, str]): The map of file paths to their content.
    """
    print("\n--- Project File Hierarchy ---")
    print(f"📁 {project_slug}/")

    # Use a dictionary to build the tree structure
    tree = {}
    for path in sorted(file_tree.keys()):
        parts = path.split('/')
        current_level = tree
        for part in parts[:-1]:
            current_level = current_level.setdefault(part, {})
        current_level[parts[-1]] = len(file_tree[path].encode('utf-8'))

    def print_tree(d: Dict, prefix: str = "  "):
        # Sort items: directories first, then files
        items = sorted(d.items(), key=lambda x: isinstance(x[1], dict), reverse=True)
        for i, (key, value) in enumerate(items):
            is_last = i == (len(items) - 1)
            connector = "└── " if is_last else "├── "

            if isinstance(value, dict):
                print(f"{prefix}{connector}📁 {key}/")
                new_prefix = prefix + ("    " if is_last else "│   ")
                print_tree(value, new_prefix)
            else:
                print(f"{prefix}{connector}📄 {key} ({value} bytes)")

    print_tree(tree)
    print("----------------------------\n")

def generate_project(project_slug: str, file_tree: Dict[str, str]):
    """
    Writes the project files to disk and creates a ZIP archive.

    Args:
        project_slug (str): The slug for the project directory.
        file_tree (Dict[str, str]): The map of file paths to their content.
    """
    project_dir = os.path.join(GENERATED_SITES_DIR, project_slug)
    zip_path = os.path.join(GENERATED_SITES_DIR, f"{project_slug}.zip")

    # Clean up previous generation if it exists
    if os.path.exists(project_dir):
        shutil.rmtree(project_dir)
    if os.path.exists(zip_path):
        os.remove(zip_path)

    print(f"\nGenerating project in: {project_dir}")

    # Create files
    for file_path, content in file_tree.items():
        full_path = os.path.join(project_dir, file_path)
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  ✓ Created {full_path}")

    # Create ZIP archive
    print(f"\nCreating ZIP archive: {zip_path}")
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, _, files in os.walk(project_dir):
            for file in files:
                full_path = os.path.join(root, file)
                archive_path = os.path.relpath(full_path, project_dir)
                zipf.write(full_path, archive_path)
    print("  ✓ ZIP archive created.")

    # Final output
    print("\n🎉 --- Project Generation Complete! --- 🎉")
    print(f"Project Folder: {os.path.abspath(project_dir)}")
    print(f"ZIP Archive:    {os.path.abspath(zip_path)}")
    print("----------------------------------------")


# --- User Interface ---

def get_user_input_cli(available_stacks: List[str]) -> Dict[str, Any]:
    """
    Collects project details from the user via the command line.

    Args:
        available_stacks (List[str]): List of stacks to choose from.

    Returns:
        Dict[str, Any]: A context dictionary with all user inputs.
    """
    context = {}
    print("--- Welcome to the Advanced Project Generator ---")

    # 1. Project Name
    while True:
        project_name = input("Enter your project name: ")
        if project_name.strip():
            context['project_name'] = project_name
            context['project_slug'] = create_slug(project_name)
            break
        print("Project name cannot be empty.")

    # 2. Stack Choice
    print("Available stacks:", ", ".join(available_stacks))
    while True:
        stack = input(f"Choose a stack ({'/'.join(available_stacks)}): ").lower()
        if stack in available_stacks:
            context['stack'] = stack
            break
        print(f"Invalid stack. Please choose from: {', '.join(available_stacks)}")

    # 3. Pages
    pages_str = input("Enter page names (e.g., home, about, contact): ")
    context['pages'] = [p.strip() for p in pages_str.split(',') if p.strip()]

    # 4. Colors
    context['primary_color'] = input("Enter a primary color (e.g., #4a90e2): ") or "#4a90e2"
    context['text_color'] = input("Enter a text color (e.g., #333333): ") or "#333333"

    # 5. Font Family
    context['font_family'] = input("Enter a font family (e.g., 'Arial, sans-serif'): ") or "'Helvetica Neue', Arial, sans-serif"

    # 6. Optional Features
    context['feature_gallery'] = input("Include a photo gallery? (y/N): ").lower() == 'y'
    context['feature_pricing'] = input("Include a pricing table? (y/N): ").lower() == 'y'
    context['feature_testimonials'] = input("Include testimonials? (y/N): ").lower() == 'y'

    # 7. CTA text
    context['cta_text'] = input("Enter Call-to-Action text (e.g., 'Get Started'): ") or "Learn More"

    return context


# --- Main Execution ---

def main_cli():
    """Main function to run the CLI-based agent."""
    try:
        all_templates = load_templates(TEMPLATES_FILE_PATH)
    except (FileNotFoundError, json.JSONDecodeError):
        print("\nScript cannot continue without valid templates. Exiting.")
        return

    available_stacks = list(all_templates.keys())

    # Get user input
    user_context = get_user_input_cli(available_stacks)

    # Build dynamic context (nav links, feature sections)
    user_context = build_dynamic_context(user_context)

    # Select the templates for the chosen stack, accounting for the 'files' key
    chosen_stack = user_context['stack']
    stack_templates = all_templates.get(chosen_stack, {}).get("files", {})
    if not stack_templates:
        print(f"Error: No file templates found for stack '{chosen_stack}'. Check your prompts.json.")
        return

    # Generate an in-memory representation of the files
    file_tree = generate_file_tree(stack_templates, user_context)

    # Display the hierarchy and ask for confirmation
    print_hierarchy(user_context['project_slug'], file_tree)

    while True:
        confirm = input("Proceed with file generation? (y/N): ").lower().strip()
        if confirm == 'y':
            generate_project(user_context['project_slug'], file_tree)
            break
        elif confirm == 'n' or confirm == '':
            print("Operation cancelled by user.")
            break
        else:
            print("Invalid input. Please enter 'y' or 'n'.")


if __name__ == "__main__":
    # Ensure the main output directory exists
    os.makedirs(GENERATED_SITES_DIR, exist_ok=True)
    main_cli()
