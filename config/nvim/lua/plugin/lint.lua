-- TODO: add linting for github action

return {
  "mfussenegger/nvim-lint",
  lazy = true,
  event = { "BufReadPre", "BufNewFile" },
  config = function()
    local lint = require "lint"
    local uv = vim.uv or vim.loop

    lint.linters.bun_lint = {
      cmd = "bun",
      args = {
        "lint",
        "--no-script",
        "--format",
        "github",
        "--stdin",
        "--stdin-filename",
        function()
          return vim.api.nvim_buf_get_name(0)
        end,
      },
      stdin = true,
      stream = "stdout",
      ignore_exitcode = true,
      parser = (require "lint.parser").from_pattern(
        "::([^ ]+) file=(.*),line=(%d+),col=(%d+),endLine=(%d+),endColumn=(%d+),title=(.*)::(.*)",
        { "severity", "file", "lnum", "col", "end_lnum", "end_col", "code", "message" },
        { error = vim.diagnostic.severity.ERROR, warning = vim.diagnostic.severity.WARN },
        { source = "bun-lint" },
        {}
      ),
    }

    require("lint").linters.vp_lint = {
      cmd = function()
        local local_binary = vim.fn.fnamemodify("./node_modules/.bin/vp", ":p")
        return uv.fs_stat(local_binary) and local_binary or "vp"
      end,
      args = { "lint", "--format", "github" },
      stdin = false,
      stream = "stdout",
      ignore_exitcode = true,
      parser = (require "lint.parser").from_pattern(
        "::([^ ]+) file=(.*),line=(%d+),endLine=(%d+),col=(%d+),endColumn=(%d+),title=(.*)::(.*)",
        { "severity", "file", "lnum", "end_lnum", "col", "end_col", "code", "message" },
        { error = vim.diagnostic.severity.ERROR, warning = vim.diagnostic.severity.WARN },
        { source = "vp-lint" },
        {}
      ),
    }

    local oxlint_root_files = {
      "oxlint.json",
      ".oxlintrc.json",
      ".oxlintrc.jsonc",
      "oxlint.config.js",
      "oxlint.config.ts",
      ".oxlint.json",
      ".oxlint.jsonc",
      "oxc.json",
    }
    local biome_root_files = { "biome.json", "biome.jsonc" }
    local eslint_root_files = {
      ".eslintrc",
      ".eslintrc.json",
      ".eslintrc.js",
      "eslint.config.cjs",
      "eslint.config.js",
      "eslint.config.mjs",
    }

    local function exists(file)
      return uv.fs_stat(file) ~= nil
    end

    local function has_any_file(dir, files)
      return vim.fs.find(files, { upward = true, path = dir, limit = 1 })[1] ~= nil
    end

    local function has_vite_plus(dir)
      local config = vim.fs.find("vite.config.ts", { upward = true, path = dir, limit = 1 })[1]
      if not config then
        return false
      end
      local package = vim.fs.dirname(config) .. "/package.json"
      if not exists(package) then
        return false
      end
      local pkg = vim.fn.readfile(package)
      if not pkg or #pkg == 0 then
        return false
      end
      return table.concat(pkg, "\n"):find "vite%-plus" ~= nil
    end

    local function javascript_linter(bufnr)
      local dir = vim.fs.dirname(vim.api.nvim_buf_get_name(bufnr))
      if has_vite_plus(dir) then
        return { "vp_lint" }
      elseif has_any_file(dir, oxlint_root_files) then
        return { "oxlint" }
      elseif has_any_file(dir, biome_root_files) then
        return { "biomejs" }
      elseif has_any_file(dir, eslint_root_files) then
        return { "eslint_d" }
      else
        return { "bun_lint" }
      end
    end

    local js_linter = { "bun_lint" }

    lint.linters_by_ft = {
      astro = js_linter,
      css = js_linter,
      fish = { "fish" },
      javascript = js_linter,
      javascriptreact = js_linter,
      lua = { "luacheck" },
      markdown = { "vale" },
      sh = { "shellcheck" },
      nix = { "nix" },
      php = { "php" },
      python = { "python", "flake8" },
      rust = { "clippy" },
      svelte = js_linter,
      typescript = js_linter,
      typescriptreact = js_linter,
      vue = js_linter,
    }

    local lint_augroup = vim.api.nvim_create_augroup("lint", { clear = true })

    local function lintable(bufnr)
      local bt = vim.bo[bufnr].buftype
      return bt == "" or bt == "nowrite"
    end

    local function buf_linters(bufnr, filetype)
      if filetype == "markdown" then
        local bufname = vim.api.nvim_buf_get_name(bufnr)
        if
          bufname:match "codecompanion"
          or bufname:match "CodeCompanion"
          or bufname:match "Avante"
          or bufname:match "copilot%-"
        then
          return {}
        end
        return nil
      elseif filetype == "sh" then
        local filename = vim.fn.bufname(bufnr)
        if filename:match "%.env$" then
          return {}
        end
        return nil
      end
      return nil
    end

    local last_lint_tick = {}

    local function active_linters(bufnr, ft)
      local names = buf_linters(bufnr, ft)
      if names then
        return names
      end
      if lint.linters_by_ft[ft] == js_linter then
        return javascript_linter(bufnr)
      end
      return lint.linters_by_ft[ft] or {}
    end

    local function has_stdin_linter(bufnr, ft)
      for _, name in ipairs(active_linters(bufnr, ft)) do
        local linter = lint.linters[name]
        if linter and linter.stdin then
          return true
        end
      end
      return false
    end

    local function run_lint(bufnr, force)
      if not lintable(bufnr) then
        return
      end
      local tick = vim.api.nvim_buf_get_changedtick(bufnr)
      if not force and last_lint_tick[bufnr] == tick then
        return
      end
      last_lint_tick[bufnr] = tick
      local ft = vim.bo[bufnr].filetype
      vim.api.nvim_buf_call(bufnr, function()
        local opts = { ignore_errors = true }
        if lint.linters_by_ft[ft] == js_linter then
          opts.cwd = vim.fs.dirname(vim.api.nvim_buf_get_name(bufnr))
        end
        lint.try_lint(active_linters(bufnr, ft), opts)
      end)
    end

    local auto_lint = false
    local lint_timer = nil

    local function cancel_pending_lint()
      if lint_timer then
        lint_timer:close()
        lint_timer = nil
      end
    end

    local function immediate_lint(bufnr)
      cancel_pending_lint()
      run_lint(bufnr)
    end

    local function debounced_lint(bufnr, delay)
      cancel_pending_lint()
      local timer
      timer = vim.defer_fn(function()
        if lint_timer == timer then
          lint_timer = nil
          run_lint(bufnr)
        end
      end, delay or 300)
      lint_timer = timer
    end

    vim.api.nvim_create_autocmd({ "BufReadPost", "BufWritePost" }, {
      group = lint_augroup,
      callback = function(args)
        if auto_lint then
          immediate_lint(args.buf)
        end
      end,
    })

    vim.api.nvim_create_autocmd("InsertLeave", {
      group = lint_augroup,
      callback = function(args)
        if not auto_lint then
          return
        end
        local bufnr = args.buf
        -- file-based linters can't lint unsaved changes; skip unless a linter uses stdin
        if vim.bo[bufnr].modified and not has_stdin_linter(bufnr, vim.bo[bufnr].filetype) then
          return
        end
        debounced_lint(bufnr, 300)
      end,
    })

    vim.api.nvim_create_autocmd("BufDelete", {
      group = lint_augroup,
      callback = function(args)
        last_lint_tick[args.buf] = nil
      end,
    })

    vim.keymap.set("n", "<leader>ll", function()
      if not auto_lint then
        auto_lint = true
        vim.notify("Automatic linting enabled", vim.log.levels.INFO)
      end
      run_lint(vim.api.nvim_get_current_buf(), true)
    end, { desc = "Enable automatic linting and lint current file" })

    vim.keymap.set("n", "<leader>lL", function()
      if auto_lint then
        auto_lint = false
        cancel_pending_lint()
        vim.notify("Automatic linting disabled", vim.log.levels.INFO)
      end
    end, { desc = "Disable automatic linting" })
  end,
}
