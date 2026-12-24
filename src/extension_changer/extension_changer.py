#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Enhanced Extension Changer

Created by Naveen Vasudevan <naveenovan@gmail.com>
GitHub: https://github.com/kuroonai/exchange

A cross-platform utility for batch changing file extensions with multiprocessing support.
"""

import os
import sys
import pathlib
import multiprocessing

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QProgressBar, QFileDialog,
    QComboBox, QCheckBox, QGroupBox, QSlider, QTableWidget,
    QTableWidgetItem, QDialog, QFrame, QMessageBox
)
from PySide6.QtCore import Qt, QThread, Signal, Slot
from PySide6.QtGui import QIcon

try:
    from .core import (
        _change_extension_job, has_extension, new_path_for,
        normalize_extension, rename_file,
    )
except ImportError:  # run directly as a script: python extension_changer.py
    from core import (
        _change_extension_job, has_extension, new_path_for,
        normalize_extension, rename_file,
    )


class ConversionThread(QThread):
    """Worker thread for file conversion operations"""
    progress_updated = Signal(int, int)  # current, total
    status_updated = Signal(str)
    # success_count, total_count, results: list of (file, ok, new_path, message)
    conversion_finished = Signal(int, int, list)

    def __init__(self, files, to_ext, keep_original, use_mp, cpu_cores):
        super().__init__()
        self.files = list(files)
        self.to_ext = to_ext
        self.keep_original = keep_original
        self.use_mp = use_mp
        self.cpu_cores = max(1, int(cpu_cores))
        self.cancel = False

    def run(self):
        """Convert files in background thread"""
        file_count = len(self.files)
        jobs = [(f, self.to_ext, self.keep_original) for f in self.files]
        results = []

        self.status_updated.emit("Processing files...")

        try:
            if self.use_mp and file_count > 1 and self.cpu_cores > 1:
                self._run_pool(jobs, results)
            else:
                for job in jobs:
                    if self.cancel:
                        break
                    results.append(_change_extension_job(job))
                    self.progress_updated.emit(len(results), file_count)
        except Exception as e:
            self.status_updated.emit(f"Error: {e}")
        else:
            success_count = sum(1 for r in results if r[1])
            if self.cancel:
                self.status_updated.emit(
                    f"Cancelled - {success_count}/{file_count} files processed"
                )
            else:
                self.status_updated.emit(
                    f"Completed - {success_count}/{file_count} files processed successfully"
                )

        success_count = sum(1 for r in results if r[1])
        self.conversion_finished.emit(success_count, file_count, results)

    def _run_pool(self, jobs, results):
        """Process jobs in a process pool, reporting progress as they finish."""
        # "spawn" everywhere: forking a process that has Qt threads is unsafe.
        ctx = multiprocessing.get_context("spawn")
        # Windows cannot wait on more than ~60 worker processes at once
        processes = min(self.cpu_cores, len(jobs), 60)
        chunksize = max(1, len(jobs) // (processes * 8))
        pool = ctx.Pool(processes=processes)
        try:
            for result in pool.imap_unordered(_change_extension_job, jobs, chunksize):
                results.append(result)
                self.progress_updated.emit(len(results), len(jobs))
                if self.cancel:
                    break
        finally:
            pool.terminate()
            pool.join()


class PreviewDialog(QDialog):
    """Dialog for previewing file changes"""
    def __init__(self, files, from_ext, to_ext, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Preview Changes")
        self.resize(600, 400)

        layout = QVBoxLayout()

        # Header
        header_label = QLabel(f"Preview of extension changes ({from_ext} → {to_ext})")
        layout.addWidget(header_label)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Original Filename", "New Filename"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)

        # Limit preview to first 100 files
        preview_files = files[:100]
        self.table.setRowCount(len(preview_files))

        for row, file in enumerate(preview_files):
            old_name = pathlib.Path(file).name
            new_name = new_path_for(file, to_ext).name

            self.table.setItem(row, 0, QTableWidgetItem(old_name))
            self.table.setItem(row, 1, QTableWidgetItem(new_name))

        self.table.resizeColumnsToContents()
        layout.addWidget(self.table)

        # Footer
        if len(files) > 100:
            footer_text = f"Showing first 100 of {len(files)} files"
        else:
            footer_text = f"Showing all {len(files)} files"
        footer_label = QLabel(footer_text)
        layout.addWidget(footer_label)

        # Close button
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(close_button)
        layout.addLayout(button_layout)

        self.setLayout(layout)


class ExtensionChanger(QMainWindow):
    def __init__(self, icon_path=None):
        super().__init__()

        self.setWindowTitle("Extension Changer")
        self.setMinimumSize(600, 500)

        # Set icon if available
        if icon_path and os.path.exists(str(icon_path)):
            self.setWindowIcon(QIcon(str(icon_path)))

        # Initialize variables
        self.files = []
        self.extensions = set()
        self.processing = False
        self.worker_thread = None

        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # Title
        title_label = QLabel("Extension Changer")
        title_label.setStyleSheet("font-size: 16pt; font-weight: bold;")
        main_layout.addWidget(title_label)

        # Separator
        separator1 = QFrame()
        separator1.setFrameShape(QFrame.HLine)
        separator1.setFrameShadow(QFrame.Sunken)
        main_layout.addWidget(separator1)

        # Source section
        source_layout = QHBoxLayout()
        source_label = QLabel("Source:")
        source_label.setMinimumWidth(80)
        self.folder_path = QLineEdit()
        self.folder_path.setReadOnly(True)
        browse_folder_button = QPushButton("Browse Folder")
        browse_folder_button.clicked.connect(self.browse_folder)

        source_layout.addWidget(source_label)
        source_layout.addWidget(self.folder_path)
        source_layout.addWidget(browse_folder_button)
        main_layout.addLayout(source_layout)

        # Files section
        files_layout = QHBoxLayout()
        files_label = QLabel("Or select files:")
        files_label.setMinimumWidth(80)
        self.files_path = QLineEdit()
        self.files_path.setReadOnly(True)
        browse_files_button = QPushButton("Browse Files")
        browse_files_button.clicked.connect(self.browse_files)

        files_layout.addWidget(files_label)
        files_layout.addWidget(self.files_path)
        files_layout.addWidget(browse_files_button)
        main_layout.addLayout(files_layout)

        # Separator
        separator2 = QFrame()
        separator2.setFrameShape(QFrame.HLine)
        separator2.setFrameShadow(QFrame.Sunken)
        main_layout.addWidget(separator2)

        # Extension options group
        ext_group = QGroupBox("Extension Options")
        ext_layout = QVBoxLayout()

        # From extension
        from_layout = QHBoxLayout()
        from_label = QLabel("From:")
        from_label.setMinimumWidth(80)
        self.from_ext = QComboBox()
        self.from_ext.currentIndexChanged.connect(self.update_matching_files)

        from_layout.addWidget(from_label)
        from_layout.addWidget(self.from_ext)
        from_layout.addStretch()
        ext_layout.addLayout(from_layout)

        # To extension
        to_layout = QHBoxLayout()
        to_label = QLabel("To:")
        to_label.setMinimumWidth(80)
        self.to_ext = QLineEdit()
        self.to_ext.setPlaceholderText("e.g. .txt")

        to_layout.addWidget(to_label)
        to_layout.addWidget(self.to_ext)
        to_layout.addStretch()
        ext_layout.addLayout(to_layout)

        # Keep original checkbox
        self.keep_original = QCheckBox("Keep original files (create copies)")
        ext_layout.addWidget(self.keep_original)

        ext_group.setLayout(ext_layout)
        main_layout.addWidget(ext_group)

        # Separator
        separator3 = QFrame()
        separator3.setFrameShape(QFrame.HLine)
        separator3.setFrameShadow(QFrame.Sunken)
        main_layout.addWidget(separator3)

        # Advanced options group
        adv_group = QGroupBox("Advanced Options")
        adv_layout = QVBoxLayout()

        # Multiprocessing checkbox
        self.use_mp = QCheckBox("Use multiprocessing (faster for many files)")
        self.use_mp.setChecked(True)
        adv_layout.addWidget(self.use_mp)

        # CPU cores slider
        cores_layout = QHBoxLayout()
        cores_label = QLabel("CPU cores to use:")
        self.cpu_cores = QSlider(Qt.Horizontal)
        self.cpu_cores.setMinimum(1)
        self.cpu_cores.setMaximum(multiprocessing.cpu_count())
        self.cpu_cores.setValue(multiprocessing.cpu_count())
        self.cores_value = QLabel(str(self.cpu_cores.value()))

        self.cpu_cores.valueChanged.connect(lambda v: self.cores_value.setText(str(v)))

        cores_layout.addWidget(cores_label)
        cores_layout.addWidget(self.cpu_cores)
        cores_layout.addWidget(self.cores_value)
        adv_layout.addLayout(cores_layout)

        adv_group.setLayout(adv_layout)
        main_layout.addWidget(adv_group)

        # Separator
        separator4 = QFrame()
        separator4.setFrameShape(QFrame.HLine)
        separator4.setFrameShadow(QFrame.Sunken)
        main_layout.addWidget(separator4)

        # Status section
        self.status_label = QLabel("Status: Ready")
        main_layout.addWidget(self.status_label)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        main_layout.addWidget(self.progress_bar)

        # Progress text
        self.progress_text = QLabel("0/0 files processed")
        main_layout.addWidget(self.progress_text)

        # Separator
        separator5 = QFrame()
        separator5.setFrameShape(QFrame.HLine)
        separator5.setFrameShadow(QFrame.Sunken)
        main_layout.addWidget(separator5)

        # Buttons section
        buttons_layout = QHBoxLayout()

        self.convert_button = QPushButton("Convert")
        self.convert_button.clicked.connect(self.start_conversion)

        self.preview_button = QPushButton("Preview")
        self.preview_button.clicked.connect(self.preview_changes)

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.clicked.connect(self.cancel_operation)
        self.cancel_button.setVisible(False)

        self.exit_button = QPushButton("Exit")
        self.exit_button.clicked.connect(self.close)

        buttons_layout.addWidget(self.convert_button)
        buttons_layout.addWidget(self.preview_button)
        buttons_layout.addWidget(self.cancel_button)
        buttons_layout.addStretch()
        buttons_layout.addWidget(self.exit_button)

        main_layout.addLayout(buttons_layout)

    def browse_folder(self):
        """Open folder browser dialog"""
        folder_path = QFileDialog.getExistingDirectory(self, "Select Folder")
        if folder_path:
            if not self.load_folder(folder_path):
                return
            self.folder_path.setText(folder_path)
            self.files_path.clear()  # Clear files selection
            self.set_status(f"Found {len(self.files)} files in folder")

    def load_folder(self, folder_path):
        """Read the files of a folder into the file list"""
        try:
            self.files = sorted(
                os.path.join(folder_path, f)
                for f in os.listdir(folder_path)
                if os.path.isfile(os.path.join(folder_path, f))
            )
        except OSError as e:
            QMessageBox.critical(self, "Error", f"Error accessing folder: {e}")
            return False
        self.update_extension_list()
        return True

    def browse_files(self):
        """Open file browser dialog"""
        files, _ = QFileDialog.getOpenFileNames(self, "Select Files")
        if files:
            self.files = files
            self.files_path.setText(f"{len(files)} files selected")
            self.folder_path.clear()  # Clear folder selection

            self.update_extension_list()
            self.set_status(f"Selected {len(self.files)} files")

    def set_status(self, status):
        self.status_label.setText(f"Status: {status}")

    def update_extension_list(self, select=None):
        """Update the extension dropdown with available extensions"""
        self.extensions = {
            ext for ext in (pathlib.Path(f).suffix for f in self.files) if ext
        }
        ext_list = sorted(self.extensions)

        # Repopulating must not overwrite the status set by the caller
        self.from_ext.blockSignals(True)
        self.from_ext.clear()
        self.from_ext.addItems(ext_list)
        if select in ext_list:
            self.from_ext.setCurrentIndex(ext_list.index(select))
        self.from_ext.blockSignals(False)

    def update_matching_files(self):
        """Update count of matching files"""
        current_ext = self.from_ext.currentText()
        if current_ext and not self.processing:
            matching_files = self.get_files_with_extension(current_ext)
            self.set_status(f"{len(matching_files)} files match the selected extension")

    def get_files_with_extension(self, extension):
        """Filter files by extension"""
        return [f for f in self.files if has_extension(f, extension)]

    # Kept for backwards compatibility; the implementation lives in core.py
    rename_file = staticmethod(rename_file)

    def validated_request(self):
        """Return (from_ext, to_ext, matching_files) or None after warning the user"""
        from_ext = self.from_ext.currentText()

        if not from_ext:
            QMessageBox.warning(self, "Warning", "Please select a source extension first")
            return None

        if not self.to_ext.text().strip():
            QMessageBox.warning(self, "Warning", "Please enter a destination extension")
            return None

        try:
            to_ext = normalize_extension(self.to_ext.text())
        except ValueError as e:
            QMessageBox.warning(self, "Warning", f"Invalid destination extension. {e}.")
            return None

        if to_ext == from_ext:
            QMessageBox.information(
                self, "Info", "The source and destination extensions are the same"
            )
            return None

        matching_files = self.get_files_with_extension(from_ext)
        if not matching_files:
            QMessageBox.information(self, "Info", "No files match the selected extension")
            return None

        return from_ext, to_ext, matching_files

    def preview_changes(self):
        """Show preview of changes"""
        request = self.validated_request()
        if request is None:
            return
        from_ext, to_ext, matching_files = request

        preview_dialog = PreviewDialog(matching_files, from_ext, to_ext, self)
        preview_dialog.exec()

    def start_conversion(self):
        """Start the conversion process"""
        if self.processing:
            return
        request = self.validated_request()
        if request is None:
            return
        from_ext, to_ext, matching_files = request

        keep_original = self.keep_original.isChecked()
        action = "Copy" if keep_original else "Rename"
        reply = QMessageBox.question(
            self,
            "Confirm Conversion",
            f"{action} {len(matching_files)} files from {from_ext} to {to_ext}?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        # Update UI for processing
        self.progress_bar.setMaximum(len(matching_files))
        self.progress_bar.setValue(0)
        self.progress_text.setText(f"0/{len(matching_files)} files processed")

        self.convert_button.setVisible(False)
        self.preview_button.setVisible(False)
        self.cancel_button.setVisible(True)
        self.exit_button.setEnabled(False)

        self.processing = True
        self.worker_thread = ConversionThread(
            matching_files,
            to_ext,
            keep_original,
            self.use_mp.isChecked(),
            self.cpu_cores.value(),
        )
        self.worker_thread.progress_updated.connect(self.update_progress)
        self.worker_thread.status_updated.connect(self.update_status)
        self.worker_thread.conversion_finished.connect(self.conversion_finished)
        self.worker_thread.start()

    def cancel_operation(self):
        """Cancel the current operation"""
        if self.processing and self.worker_thread:
            self.worker_thread.cancel = True
            self.set_status("Cancelling...")

    @Slot(int, int)
    def update_progress(self, current, total):
        """Update progress bar and text"""
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)
        self.progress_text.setText(f"{current}/{total} files processed")

    @Slot(str)
    def update_status(self, status):
        """Update status label"""
        self.set_status(status)

    @Slot(int, int, list)
    def conversion_finished(self, success_count, total_count, results):
        """Handle conversion completion"""
        self.convert_button.setVisible(True)
        self.preview_button.setVisible(True)
        self.cancel_button.setVisible(False)
        self.exit_button.setEnabled(True)
        self.processing = False
        self.worker_thread.wait()

        self.refresh_files(results)

        failures = [(f, msg) for f, ok, _, msg in results if not ok]
        if failures:
            shown = "\n".join(
                f"{pathlib.Path(f).name}: {msg}" for f, msg in failures[:15]
            )
            if len(failures) > 15:
                shown += f"\n... and {len(failures) - 15} more"
            QMessageBox.warning(
                self,
                "Some files were not converted",
                f"{len(failures)} of {total_count} files could not be converted:\n\n{shown}",
            )

    def refresh_files(self, results):
        """Bring the file list up to date with what is on disk after a run"""
        previous_ext = self.from_ext.currentText()
        folder = self.folder_path.text()
        if folder:
            try:
                self.files = sorted(
                    os.path.join(folder, f)
                    for f in os.listdir(folder)
                    if os.path.isfile(os.path.join(folder, f))
                )
            except OSError:
                self.files = []
        else:
            renamed = {
                f: new_path for f, ok, new_path, _ in results
                if ok and not os.path.exists(f)
            }
            self.files = [renamed.get(f, f) for f in self.files]
            self.files_path.setText(f"{len(self.files)} files selected")
        self.update_extension_list(select=previous_ext)

    def closeEvent(self, event):
        """Do not tear the window down while the worker thread is running"""
        if self.processing and self.worker_thread:
            self.worker_thread.cancel = True
            self.worker_thread.wait()
        event.accept()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # Use Fusion style for a consistent look

    window = ExtensionChanger()
    window.show()

    sys.exit(app.exec())
