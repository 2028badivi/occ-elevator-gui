# Welcome to the Virginia Commonwealth University (VCU) OpenCyberCity (OCC) testbed elevator GUI GitHub repository

This repo includes the code in Python using the GUIzero library to render a Graphical User Interface, GUI, to represent an elevator subsystem in the testbed.

For more information about VCU Open Cyber City, you can visit the following link in your browser: https://www.occtestbed.com/

<img width="812" height="651" alt="image" src="https://github.com/user-attachments/assets/d8ae3322-c23c-414e-809f-e88b9ca9aed3" />

To render on MacOS:

```bash


gh repo clone https://github.com/2028badivi/occ-elevator-gui

cd occ-elevator-gui
python3 -m venv .venv


source /Users/<USER_ID>/<PATH_TO_CLONED_FOLDER>/.venv/bin/activate
./.venv/bin/python elevator_gui.py

```

The GUI should render in its own window. Please be aware of some potential version compatibility issues.

If you didn't previsouly install GUIzero, then you should do so in order for it to work. GUIzero is a framework for the Graphical User Interface (GUI) that I used:

```bash
sudo apt install guizero
```

Guizero might also be pip installable now.

or you can also do:

```bash
brew install python
pip3 install guizero
```
