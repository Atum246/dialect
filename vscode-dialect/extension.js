const vscode = require('vscode');
const { exec } = require('child_process');
const path = require('path');

function activate(context) {
    console.log('Dialect Language Support is now active!');

    // Run Dialect file
    let runCmd = vscode.commands.registerCommand('dialect.run', () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('No active editor');
            return;
        }

        const filePath = editor.document.fileName;
        const config = vscode.workspace.getConfiguration('dialect');
        const dialectPath = config.get('executablePath', 'dialect');

        // Save file first
        editor.document.save().then(() => {
            const terminal = vscode.window.createTerminal('Dialect');
            terminal.show();
            terminal.sendText(`${dialectPath} "${filePath}"`);
        });
    });

    // Open REPL
    let replCmd = vscode.commands.registerCommand('dialect.repl', () => {
        const config = vscode.workspace.getConfiguration('dialect');
        const dialectPath = config.get('executablePath', 'dialect');
        const terminal = vscode.window.createTerminal('Dialect REPL');
        terminal.show();
        terminal.sendText(`${dialectPath} repl`);
    });

    // Check file
    let checkCmd = vscode.commands.registerCommand('dialect.check', () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('No active editor');
            return;
        }

        const filePath = editor.document.fileName;
        const config = vscode.workspace.getConfiguration('dialect');
        const dialectPath = config.get('executablePath', 'dialect');

        editor.document.save().then(() => {
            exec(`${dialectPath} check "${filePath}"`, (err, stdout, stderr) => {
                if (err) {
                    vscode.window.showErrorMessage(stderr || stdout);
                } else {
                    vscode.window.showInformationMessage(stdout.trim());
                }
            });
        });
    });

    context.subscriptions.push(runCmd, replCmd, checkCmd);

    // Diagnostics (error checking)
    const diagnosticCollection = vscode.languages.createDiagnosticCollection('dialect');
    context.subscriptions.push(diagnosticCollection);

    if (vscode.window.activeTextEditor) {
        updateDiagnostics(vscode.window.activeTextEditor.document, diagnosticCollection);
    }

    context.subscriptions.push(
        vscode.workspace.onDidChangeTextDocument(event => {
            if (event.document.languageId === 'dialect') {
                updateDiagnostics(event.document, diagnosticCollection);
            }
        })
    );

    context.subscriptions.push(
        vscode.window.onDidChangeActiveTextEditor(editor => {
            if (editor && editor.document.languageId === 'dialect') {
                updateDiagnostics(editor.document, diagnosticCollection);
            }
        })
    );
}

function updateDiagnostics(document, diagnosticCollection) {
    if (document.languageId !== 'dialect') return;

    const config = vscode.workspace.getConfiguration('dialect');
    const dialectPath = config.get('executablePath', 'dialect');
    const filePath = document.fileName;

    exec(`${dialectPath} check "${filePath}"`, (err, stdout, stderr) => {
        const diagnostics = [];

        if (err && stderr) {
            // Parse error output for line numbers
            const lines = stderr.split('\n');
            for (const line of lines) {
                const match = line.match(/line (\d+)/i);
                if (match) {
                    const lineNum = parseInt(match[1]) - 1;
                    const range = new vscode.Range(lineNum, 0, lineNum, 1000);
                    const diagnostic = new vscode.Diagnostic(
                        range,
                        line.trim(),
                        vscode.DiagnosticSeverity.Error
                    );
                    diagnostics.push(diagnostic);
                }
            }
        }

        diagnosticCollection.set(document.uri, diagnostics);
    });
}

function deactivate() {}

module.exports = {
    activate,
    deactivate
};
