# Bring an existing codebase

Choose a small, redistributable part of a project and a ticket with observable behavior. Include a candidate README that explains the application, setup, ticket, and public tests. Keep the reference solution outside the candidate files.

From the lab root, package selected files from a checkout. This example creates a variant of the bundled Python ticket. Substitute the actual paths from your own repo.

```shell
python pack_exercise.py exercises/python-checkout/starter --title "Investigate shipping eligibility" --language Python --summary "Trace the checkout policy and verify the threshold." --kind "Bug fix" --entry checkout/shipping.py --file checkout/routes.py --file tests/test_quotes.py --output checkout-practice.json
```

The packer includes the README and entry automatically. Repeat `--file` for each extra file, including dependencies and configuration needed to understand the exercise. Set `--readme` when the candidate guide has a different name. Review the resulting JSON. Add optional walkthrough steps as objects with `title` and `body` strings.

Import the package in the workbench and review the preview before publishing it to your installation. Anyone who can access the installation can find the published ticket and files in the exercise catalog or open them directly with the revision link. To share across installations, send the JSON package to the other developer. They can import the same content locally, edit it, ask questions, and inspect model proposals using their own ChatGPT account.

The app accepts UTF-8 text packages up to 2 MiB with at most 200 files and 256 KiB per file. The agent has a smaller context budget. Keep examples focused. Including a project's upstream license and notices in the package helps preserve attribution.
