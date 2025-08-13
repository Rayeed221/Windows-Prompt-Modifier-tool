# Pop-up Visualiser (BETA)

A text enhancement tool that uses AI to improve your writing with a simple hotkey.

## Installation Steps

### Step 1: Download and Extract
1. **Download** the project zip file
2. **Extract** all files to a folder of your choice

### Step 2: Install
1. **Double-click** the `install.bat` file
2. **Wait** for the installation to complete
3. A command window will appear and install everything automatically

### Step 3: Check Required Files
Before running, make sure these files are present in your folder:
- `install.bat` ✓
- `start.bat` ✓  
- `popup.py` ✓
- `text_enhancer.py` ✓
- `requirements.txt` ✓

### Step 4: Start the Application
1. **Double-click** `start.bat` to run the program
2. The application will start in the background

## How to Use

1. **Select any text** in any application (Word, browser, etc.)
2. **Press Ctrl+Shift** to enhance the text
3. The enhanced text will automatically replace your selection

That's it! Very simple and easy to use.

## Project Structure

```
pop-up-visualiser/
├── popup.py           # Main popup library
├── text_enhancer.py   # Text enhancement tool
├── requirements.txt   # Python dependencies
├── install.bat        # Installation script
├── run.bat           # Run the text enhancer
├── uninstall.bat     # Cleanup script
├── system-prompt.txt  # AI system prompt
├── test-prompt.txt   # Test prompts
└── win-env/          # Virtual environment (created during install)
```

## Requirements

The following Python packages are required:
- `requests` - For Ollama API communication
- `keyboard` - For hotkey detection
- `pyperclip` - For clipboard operations
- Standard libraries: `tkinter`, `threading`, `json`

## Configuration

### Ollama Setup
Make sure Ollama is running locally on `http://localhost:11434` (default port).

### Customization
- Modify `system-prompt.txt` to change AI behavior
- Edit popup styling in `popup.py`
- Adjust hotkey combinations in `text_enhancer.py`

## Troubleshooting

### Common Issues

**Popup doesn't appear:**
- Ensure Ollama is running
- Check Windows permissions for the application

**Hotkey not working:**
- Run as administrator if needed
- Check for conflicting keyboard shortcuts

**Virtual environment issues:**
- Delete `win-env` folder and run `install.bat` again

### Uninstallation
```bash
uninstall.bat
```

## Technical Details

### Visual Effects
- Uses Windows DWM (Desktop Window Manager) API
- Implements blur effects through Windows composition
- Supports rounded corners on Windows 11

### AI Integration
- Connects to local Ollama instance
- Streams responses in real-time
- Supports various AI models available in Ollama

## Version

**BETA** - This is a beta version. Some features may be experimental.

## Support

For issues and feature requests, please contact support.

---

*Built with Python and Windows API for modern desktop AI integration.*