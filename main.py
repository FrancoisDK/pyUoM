import sys
import math
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, 
    QHBoxLayout, QLabel, QLineEdit, QGridLayout, QGroupBox,
    QComboBox, QPushButton, QStackedWidget, QMessageBox
)
from PySide6.QtGui import QAction, QPixmap, QIcon
from PySide6.QtCore import Qt
from CoolProp.CoolProp import PropsSI, PhaseSI


def resource_path(relative_path: str) -> str:
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return str(base_path / relative_path)


class UnitConverter(QWidget):
    """Base widget for unit conversion"""
    
    def __init__(self, title, units, conversion_factors):
        super().__init__()
        self.conversion_factors = conversion_factors
        self.init_ui(title, units)
    
    def init_ui(self, title, units):
        layout = QVBoxLayout()
        
        # Title
        title_label = QLabel(f"<h2>{title}</h2>")
        layout.addWidget(title_label)
        
        # Input section
        input_layout = QHBoxLayout()
        self.input_value = QLineEdit()
        self.input_value.setPlaceholderText("Enter value")
        self.input_unit = QComboBox()
        self.input_unit.addItems(units)
        input_layout.addWidget(QLabel("From:"))
        input_layout.addWidget(self.input_value)
        input_layout.addWidget(self.input_unit)
        layout.addLayout(input_layout)
        
        # Output section
        output_layout = QHBoxLayout()
        self.output_value = QLineEdit()
        self.output_value.setReadOnly(True)
        self.output_unit = QComboBox()
        self.output_unit.addItems(units)
        if len(units) > 1:
            self.output_unit.setCurrentIndex(1)
        output_layout.addWidget(QLabel("To:"))
        output_layout.addWidget(self.output_value)
        output_layout.addWidget(self.output_unit)
        layout.addLayout(output_layout)
        
        # Convert button
        convert_btn = QPushButton("Convert")
        convert_btn.clicked.connect(self.convert)
        layout.addWidget(convert_btn)
        
        # Connect signals for real-time conversion
        self.input_value.textChanged.connect(self.convert)
        self.input_unit.currentTextChanged.connect(self.convert)
        self.output_unit.currentTextChanged.connect(self.convert)
        
        layout.addStretch()
        self.setLayout(layout)
    
    def convert(self):
        try:
            value = float(self.input_value.text())
            from_unit = self.input_unit.currentText()
            to_unit = self.output_unit.currentText()
            
            # Convert to base unit first, then to target unit
            base_value = value * self.conversion_factors[from_unit]
            result = base_value / self.conversion_factors[to_unit]
            
            self.output_value.setText(f"{result:.6g}")
        except (ValueError, KeyError):
            self.output_value.setText("")


class DensityConverter(QWidget):
    """Density converter with API gravity support (reference at 60 F)."""

    WATER_DENSITY_60F_KG_M3 = 999.016

    def __init__(self, units, conversion_factors):
        super().__init__()
        self.conversion_factors = conversion_factors
        self._init_ui(units)

    def _init_ui(self, units):
        layout = QVBoxLayout()

        title_label = QLabel("<h2>Density</h2>")
        layout.addWidget(title_label)

        input_layout = QHBoxLayout()
        self.input_value = QLineEdit()
        self.input_value.setPlaceholderText("Enter value")
        self.input_unit = QComboBox()
        self.input_unit.addItems(units)
        input_layout.addWidget(QLabel("From:"))
        input_layout.addWidget(self.input_value)
        input_layout.addWidget(self.input_unit)
        layout.addLayout(input_layout)

        output_layout = QHBoxLayout()
        self.output_value = QLineEdit()
        self.output_value.setReadOnly(True)
        self.output_unit = QComboBox()
        self.output_unit.addItems(units)
        if len(units) > 1:
            self.output_unit.setCurrentIndex(1)
        output_layout.addWidget(QLabel("To:"))
        output_layout.addWidget(self.output_value)
        output_layout.addWidget(self.output_unit)
        layout.addLayout(output_layout)

        self.input_value.textChanged.connect(self._convert)
        self.input_unit.currentTextChanged.connect(self._convert)
        self.output_unit.currentTextChanged.connect(self._convert)

        layout.addStretch()
        self.setLayout(layout)

    def _convert(self):
        try:
            value = float(self.input_value.text())
            from_unit = self.input_unit.currentText()
            to_unit = self.output_unit.currentText()

            density_kg_m3 = self._to_kg_m3(value, from_unit)
            result = self._from_kg_m3(density_kg_m3, to_unit)

            self.output_value.setText(f"{result:.6g}")
        except (ValueError, KeyError, ZeroDivisionError):
            self.output_value.setText("")

    def _to_kg_m3(self, value, unit):
        if unit == "API":
            sg = 141.5 / (value + 131.5)
            return sg * self.WATER_DENSITY_60F_KG_M3
        return value * self.conversion_factors[unit]

    def _from_kg_m3(self, density_kg_m3, unit):
        if unit == "API":
            sg = density_kg_m3 / self.WATER_DENSITY_60F_KG_M3
            return 141.5 / sg - 131.5
        return density_kg_m3 / self.conversion_factors[unit]


class SteamPropertiesWidget(QWidget):
    """Steam properties from P/T using CoolProp (Water)."""

    def __init__(self):
        super().__init__()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout()

        title_label = QLabel("<h2>Steam Properties</h2>")
        layout.addWidget(title_label)

        input_group = QGroupBox("Inputs")
        input_grid = QGridLayout()

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["P + T", "P + x", "T + x", "P + h"])

        self.pressure_value = QLineEdit()
        self.pressure_value.setPlaceholderText("Pressure")
        self.pressure_units = QComboBox()
        self.pressure_units.addItems(["bar", "kPa", "Pa"])

        self.temperature_value = QLineEdit()
        self.temperature_value.setPlaceholderText("Temperature")
        self.temperature_units = QComboBox()
        self.temperature_units.addItems(["C", "K"])

        self.quality_value = QLineEdit()
        self.quality_value.setPlaceholderText("Quality (0-1)")
        self.quality_value.setStyleSheet("")

        self.enthalpy_value = QLineEdit()
        self.enthalpy_value.setPlaceholderText("Enthalpy")
        self.enthalpy_units = QComboBox()
        self.enthalpy_units.addItems(["kJ/kg", "J/kg"])

        input_grid.addWidget(QLabel("Mode:"), 0, 0)
        input_grid.addWidget(self.mode_combo, 0, 1, 1, 2)
        input_grid.addWidget(QLabel("Pressure:"), 1, 0)
        input_grid.addWidget(self.pressure_value, 1, 1)
        input_grid.addWidget(self.pressure_units, 1, 2)
        input_grid.addWidget(QLabel("Temperature:"), 2, 0)
        input_grid.addWidget(self.temperature_value, 2, 1)
        input_grid.addWidget(self.temperature_units, 2, 2)
        input_grid.addWidget(QLabel("Quality (x):"), 3, 0)
        input_grid.addWidget(self.quality_value, 3, 1)
        input_grid.addWidget(QLabel("Enthalpy:"), 4, 0)
        input_grid.addWidget(self.enthalpy_value, 4, 1)
        input_grid.addWidget(self.enthalpy_units, 4, 2)

        input_group.setLayout(input_grid)
        layout.addWidget(input_group)

        output_group = QGroupBox("Outputs")
        output_layout = QVBoxLayout()
        output_grid = QGridLayout()

        self.phase_value = QLineEdit()
        self.h_value = QLineEdit()
        self.s_value = QLineEdit()
        self.rho_value = QLineEdit()
        self.v_value = QLineEdit()
        self.cp_value = QLineEdit()
        self.mu_value = QLineEdit()
        self.k_value = QLineEdit()
        self.x_value = QLineEdit()

        self.liq_h_value = QLineEdit()
        self.liq_s_value = QLineEdit()
        self.liq_rho_value = QLineEdit()
        self.liq_v_value = QLineEdit()
        self.vap_h_value = QLineEdit()
        self.vap_s_value = QLineEdit()
        self.vap_rho_value = QLineEdit()
        self.vap_v_value = QLineEdit()

        for field in [
            self.phase_value,
            self.h_value, self.s_value, self.rho_value, self.v_value,
            self.cp_value, self.mu_value, self.k_value,
            self.x_value,
            self.liq_h_value, self.liq_s_value, self.liq_rho_value, self.liq_v_value,
            self.vap_h_value, self.vap_s_value, self.vap_rho_value, self.vap_v_value,
        ]:
            field.setReadOnly(True)

        output_grid.addWidget(QLabel("Phase:"), 0, 0)
        output_grid.addWidget(self.phase_value, 0, 1)
        output_grid.addWidget(QLabel("h (kJ/kg):"), 1, 0)
        output_grid.addWidget(self.h_value, 1, 1)
        output_grid.addWidget(QLabel("s (kJ/kg-K):"), 2, 0)
        output_grid.addWidget(self.s_value, 2, 1)
        output_grid.addWidget(QLabel("rho (kg/m³):"), 3, 0)
        output_grid.addWidget(self.rho_value, 3, 1)
        output_grid.addWidget(QLabel("v (m³/kg):"), 4, 0)
        output_grid.addWidget(self.v_value, 4, 1)
        output_grid.addWidget(QLabel("cp (kJ/kg-K):"), 5, 0)
        output_grid.addWidget(self.cp_value, 5, 1)
        output_grid.addWidget(QLabel("mu (Pa·s):"), 6, 0)
        output_grid.addWidget(self.mu_value, 6, 1)
        output_grid.addWidget(QLabel("k (W/m-K):"), 7, 0)
        output_grid.addWidget(self.k_value, 7, 1)
        output_grid.addWidget(QLabel("x (quality):"), 8, 0)
        output_grid.addWidget(self.x_value, 8, 1)

        sat_layout = QHBoxLayout()

        liq_group = QGroupBox("Saturated Liquid")
        liq_grid = QGridLayout()
        liq_grid.addWidget(QLabel("h (kJ/kg):"), 0, 0)
        liq_grid.addWidget(self.liq_h_value, 0, 1)
        liq_grid.addWidget(QLabel("s (kJ/kg-K):"), 1, 0)
        liq_grid.addWidget(self.liq_s_value, 1, 1)
        liq_grid.addWidget(QLabel("rho (kg/m³):"), 2, 0)
        liq_grid.addWidget(self.liq_rho_value, 2, 1)
        liq_grid.addWidget(QLabel("v (m³/kg):"), 3, 0)
        liq_grid.addWidget(self.liq_v_value, 3, 1)
        liq_group.setLayout(liq_grid)

        vap_group = QGroupBox("Saturated Vapor")
        vap_grid = QGridLayout()
        vap_grid.addWidget(QLabel("h (kJ/kg):"), 0, 0)
        vap_grid.addWidget(self.vap_h_value, 0, 1)
        vap_grid.addWidget(QLabel("s (kJ/kg-K):"), 1, 0)
        vap_grid.addWidget(self.vap_s_value, 1, 1)
        vap_grid.addWidget(QLabel("rho (kg/m³):"), 2, 0)
        vap_grid.addWidget(self.vap_rho_value, 2, 1)
        vap_grid.addWidget(QLabel("v (m³/kg):"), 3, 0)
        vap_grid.addWidget(self.vap_v_value, 3, 1)
        vap_group.setLayout(vap_grid)

        sat_layout.addWidget(liq_group)
        sat_layout.addWidget(vap_group)

        output_layout.addLayout(output_grid)
        output_layout.addLayout(sat_layout)

        output_group.setLayout(output_layout)
        layout.addWidget(output_group)

        for widget in [
            self.mode_combo,
            self.pressure_value, self.pressure_units,
            self.temperature_value, self.temperature_units,
            self.quality_value,
            self.enthalpy_value, self.enthalpy_units,
        ]:
            if isinstance(widget, QLineEdit):
                widget.textChanged.connect(self._recalculate)
            else:
                widget.currentTextChanged.connect(self._recalculate)

        self.mode_combo.currentTextChanged.connect(self._update_mode_fields)
        self._update_mode_fields()
        self.setLayout(layout)

    def _update_mode_fields(self):
        mode = self.mode_combo.currentText()
        use_p = mode in {"P + T", "P + x", "P + h"}
        use_t = mode in {"P + T", "T + x"}
        use_x = mode in {"P + x", "T + x"}
        use_h = mode == "P + h"

        self.pressure_value.setEnabled(use_p)
        self.pressure_units.setEnabled(use_p)
        self.temperature_value.setEnabled(use_t)
        self.temperature_units.setEnabled(use_t)
        self.quality_value.setEnabled(use_x)
        self.enthalpy_value.setEnabled(use_h)
        self.enthalpy_units.setEnabled(use_h)
        self._recalculate()

    def _recalculate(self):
        try:
            mode = self.mode_combo.currentText()
            pressure_pa = None
            temperature_k = None
            quality_invalid = False

            if mode == "P + T":
                pressure_pa = self._pressure_to_pa(
                    float(self.pressure_value.text()),
                    self.pressure_units.currentText(),
                )
                temperature_k = self._temperature_to_k(
                    float(self.temperature_value.text()),
                    self.temperature_units.currentText(),
                )
                if pressure_pa <= 0 or temperature_k <= 0:
                    raise ValueError("Invalid state")
                state = ("T", temperature_k, "P", pressure_pa)
            elif mode == "P + x":
                pressure_pa = self._pressure_to_pa(
                    float(self.pressure_value.text()),
                    self.pressure_units.currentText(),
                )
                quality = float(self.quality_value.text())
                if not (0.0 <= quality <= 1.0):
                    self.quality_value.setStyleSheet("border: 2px solid red;")
                    quality_invalid = True
                    raise ValueError("Invalid state")
                else:
                    self.quality_value.setStyleSheet("")
                if pressure_pa <= 0:
                    raise ValueError("Invalid state")
                state = ("P", pressure_pa, "Q", quality)
                temperature_k = PropsSI("T", *state, "Water")
            elif mode == "T + x":
                temperature_k = self._temperature_to_k(
                    float(self.temperature_value.text()),
                    self.temperature_units.currentText(),
                )
                quality = float(self.quality_value.text())
                if not (0.0 <= quality <= 1.0):
                    self.quality_value.setStyleSheet("border: 2px solid red;")
                    quality_invalid = True
                    raise ValueError("Invalid state")
                else:
                    self.quality_value.setStyleSheet("")
                if temperature_k <= 0:
                    raise ValueError("Invalid state")
                state = ("T", temperature_k, "Q", quality)
                pressure_pa = PropsSI("P", *state, "Water")
            else:  # P + h
                pressure_pa = self._pressure_to_pa(
                    float(self.pressure_value.text()),
                    self.pressure_units.currentText(),
                )
                enthalpy = self._enthalpy_to_j_kg(
                    float(self.enthalpy_value.text()),
                    self.enthalpy_units.currentText(),
                )
                if pressure_pa <= 0:
                    raise ValueError("Invalid state")
                state = ("P", pressure_pa, "H", enthalpy)
                temperature_k = PropsSI("T", *state, "Water")

            if mode in {"P + x", "P + h"} and temperature_k is not None:
                temp_display = self._temperature_from_k(
                    temperature_k,
                    self.temperature_units.currentText(),
                )
                self.temperature_value.blockSignals(True)
                self.temperature_value.setText(f"{temp_display:.6g}")
                self.temperature_value.blockSignals(False)

            if mode == "T + x" and pressure_pa is not None:
                pressure_display = self._pressure_from_pa(
                    pressure_pa,
                    self.pressure_units.currentText(),
                )
                self.pressure_value.blockSignals(True)
                self.pressure_value.setText(f"{pressure_display:.6g}")
                self.pressure_value.blockSignals(False)

            h = PropsSI("H", *state, "Water") / 1000.0
            s = PropsSI("S", *state, "Water") / 1000.0
            rho = PropsSI("D", *state, "Water")
            v = 1.0 / rho
            cp = PropsSI("Cpmass", *state, "Water") / 1000.0
            mu = PropsSI("V", *state, "Water")
            k = PropsSI("L", *state, "Water")

            phase_raw = PhaseSI(*state, "Water")
            self.phase_value.setText(self._format_phase(phase_raw))

            quality = None
            try:
                quality = PropsSI("Q", *state, "Water")
            except Exception:
                quality = None

            if quality is not None:
                if isinstance(quality, float) and math.isnan(quality):
                    self.x_value.setText("N/A")
                elif 0.0 <= quality <= 1.0:
                    self.x_value.setText(f"{quality:.6g}")
                else:
                    self.x_value.setText("N/A")

            if quality is not None and 0.0 <= quality <= 1.0:
                if pressure_pa is not None:
                    liq_state = ("P", pressure_pa, "Q", 0.0)
                    vap_state = ("P", pressure_pa, "Q", 1.0)
                else:
                    liq_state = ("T", temperature_k, "Q", 0.0)
                    vap_state = ("T", temperature_k, "Q", 1.0)

                liq_h = PropsSI("H", *liq_state, "Water") / 1000.0
                liq_s = PropsSI("S", *liq_state, "Water") / 1000.0
                liq_rho = PropsSI("D", *liq_state, "Water")
                liq_v = 1.0 / liq_rho

                vap_h = PropsSI("H", *vap_state, "Water") / 1000.0
                vap_s = PropsSI("S", *vap_state, "Water") / 1000.0
                vap_rho = PropsSI("D", *vap_state, "Water")
                vap_v = 1.0 / vap_rho

                self.liq_h_value.setText(f"{liq_h:.6g}")
                self.liq_s_value.setText(f"{liq_s:.6g}")
                self.liq_rho_value.setText(f"{liq_rho:.6g}")
                self.liq_v_value.setText(f"{liq_v:.6g}")
                self.vap_h_value.setText(f"{vap_h:.6g}")
                self.vap_s_value.setText(f"{vap_s:.6g}")
                self.vap_rho_value.setText(f"{vap_rho:.6g}")
                self.vap_v_value.setText(f"{vap_v:.6g}")
            else:
                self.x_value.setText("")
                for field in [
                    self.liq_h_value, self.liq_s_value, self.liq_rho_value, self.liq_v_value,
                    self.vap_h_value, self.vap_s_value, self.vap_rho_value, self.vap_v_value,
                ]:
                    field.setText("")

            self.h_value.setText(f"{h:.6g}")
            self.s_value.setText(f"{s:.6g}")
            self.rho_value.setText(f"{rho:.6g}")
            self.v_value.setText(f"{v:.6g}")
            self.cp_value.setText(f"{cp:.6g}")
            self.mu_value.setText(f"{mu:.6g}")
            self.k_value.setText(f"{k:.6g}")
        except (ValueError, ZeroDivisionError):
            if not quality_invalid:
                self.quality_value.setStyleSheet("")
            for field in [
                self.phase_value,
                self.h_value, self.s_value, self.rho_value, self.v_value,
                self.cp_value, self.mu_value, self.k_value,
                self.x_value,
                self.liq_h_value, self.liq_s_value, self.liq_rho_value, self.liq_v_value,
                self.vap_h_value, self.vap_s_value, self.vap_rho_value, self.vap_v_value,
            ]:
                field.setText("")

    @staticmethod
    def _pressure_to_pa(value, unit):
        factors = {
            "Pa": 1.0,
            "kPa": 1000.0,
            "bar": 100000.0,
        }
        return value * factors[unit]

    @staticmethod
    def _pressure_from_pa(value, unit):
        factors = {
            "Pa": 1.0,
            "kPa": 1000.0,
            "bar": 100000.0,
        }
        return value / factors[unit]

    @staticmethod
    def _temperature_to_k(value, unit):
        if unit == "K":
            return value
        return value + 273.15

    @staticmethod
    def _temperature_from_k(value, unit):
        if unit == "K":
            return value
        return value - 273.15

    @staticmethod
    def _enthalpy_to_j_kg(value, unit):
        if unit == "J/kg":
            return value
        return value * 1000.0

    @staticmethod
    def _format_phase(phase):
        phase_map = {
            "liquid": "Subcooled",
            "compressed_liquid": "Subcooled",
            "gas": "Superheated",
            "superheated_vapor": "Superheated",
            "twophase": "Saturated",
            "supercritical": "Supercritical",
            "supercritical_gas": "Supercritical",
            "supercritical_liquid": "Supercritical",
            "critical_point": "Critical",
        }
        return phase_map.get(str(phase), str(phase)).replace("_", " ").title()


class GasFlowCalculator(QWidget):
    """Gas flow calculator using mass/molar basis with P/T/Z."""

    def __init__(self):
        super().__init__()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout()

        title_label = QLabel("<h2>Gas Flow (Actual + Standard)</h2>")
        layout.addWidget(title_label)

        grid = QGridLayout()

        self.basis_combo = QComboBox()
        self.basis_combo.addItems(["Mass flow", "Molar flow"])

        self.mass_value = QLineEdit()
        self.mass_units = QComboBox()
        self.mass_units.addItems(["kg/s", "kg/h", "g/s", "g/h", "lb/s", "lb/h", "ton/h", "ton/d"])

        self.molar_value = QLineEdit()
        self.molar_units = QComboBox()
        self.molar_units.addItems([
            "gmol/s", "gmol/h", "kmol/s", "kmol/h", "kmol/d",
            "lbmol/h", "tonmol/h", "tonmol/d"
        ])

        self.mw_value = QLineEdit()
        self.mw_value.setPlaceholderText("e.g. 2.016")

        self.pressure_value = QLineEdit()
        self.pressure_units = QComboBox()
        self.pressure_units.addItems(["Pa", "kPa", "bar", "psi", "atm"])

        self.temperature_value = QLineEdit()
        self.temperature_units = QComboBox()
        self.temperature_units.addItems(["C", "K", "F"])

        self.z_value = QLineEdit()
        self.z_value.setText("1.0")

        row = 0
        grid.addWidget(QLabel("Basis:"), row, 0)
        grid.addWidget(self.basis_combo, row, 1, 1, 2)
        row += 1

        grid.addWidget(QLabel("Mass flow:"), row, 0)
        grid.addWidget(self.mass_value, row, 1)
        grid.addWidget(self.mass_units, row, 2)
        row += 1

        grid.addWidget(QLabel("Molar flow:"), row, 0)
        grid.addWidget(self.molar_value, row, 1)
        grid.addWidget(self.molar_units, row, 2)
        row += 1

        grid.addWidget(QLabel("Molecular weight (g/mol):"), row, 0)
        grid.addWidget(self.mw_value, row, 1)
        row += 1

        grid.addWidget(QLabel("Pressure:"), row, 0)
        grid.addWidget(self.pressure_value, row, 1)
        grid.addWidget(self.pressure_units, row, 2)
        row += 1

        grid.addWidget(QLabel("Temperature:"), row, 0)
        grid.addWidget(self.temperature_value, row, 1)
        grid.addWidget(self.temperature_units, row, 2)
        row += 1

        grid.addWidget(QLabel("Compressibility (Z):"), row, 0)
        grid.addWidget(self.z_value, row, 1)
        row += 1

        layout.addLayout(grid)

        self.actual_m3_s = QLineEdit()
        self.actual_m3_h = QLineEdit()
        self.actual_acfm = QLineEdit()
        self.density_kg_m3 = QLineEdit()
        self.std_density_kg_m3 = QLineEdit()
        self.std_nm3_h = QLineEdit()
        self.std_scfd = QLineEdit()
        self.std_mmscfd = QLineEdit()

        for field in [
            self.actual_m3_s, self.actual_m3_h, self.actual_acfm,
            self.density_kg_m3, self.std_density_kg_m3,
            self.std_nm3_h, self.std_scfd, self.std_mmscfd,
        ]:
            field.setReadOnly(True)

        flow_group = QGroupBox("Flow Results")
        flow_grid = QGridLayout()
        flow_grid.addWidget(QLabel("Actual (m³/s):"), 0, 0)
        flow_grid.addWidget(self.actual_m3_s, 0, 1)
        flow_grid.addWidget(QLabel("Actual (m³/h):"), 1, 0)
        flow_grid.addWidget(self.actual_m3_h, 1, 1)
        flow_grid.addWidget(QLabel("ACFM:"), 2, 0)
        flow_grid.addWidget(self.actual_acfm, 2, 1)
        flow_grid.addWidget(QLabel("Nm³/h (0C, 1 atm):"), 3, 0)
        flow_grid.addWidget(self.std_nm3_h, 3, 1)
        scfd_label = QLabel("SCFD:")
        scfd_label.setToolTip(
            "Industry standard (GPA/API): 60 F (15.56 C), 14.696 psia (101.325 kPa)"
        )
        flow_grid.addWidget(scfd_label, 4, 0)
        flow_grid.addWidget(self.std_scfd, 4, 1)
        flow_grid.addWidget(QLabel("MMSCFD:"), 5, 0)
        flow_grid.addWidget(self.std_mmscfd, 5, 1)
        flow_group.setLayout(flow_grid)

        density_group = QGroupBox("Densities")
        density_grid = QGridLayout()
        density_grid.addWidget(QLabel("Actual (kg/m³):"), 0, 0)
        density_grid.addWidget(self.density_kg_m3, 0, 1)
        density_grid.addWidget(QLabel("Standard (kg/m³, 0C, 1 atm):"), 1, 0)
        density_grid.addWidget(self.std_density_kg_m3, 1, 1)
        density_group.setLayout(density_grid)

        layout.addWidget(flow_group)
        layout.addWidget(density_group)

        self.basis_combo.currentTextChanged.connect(self._update_basis_fields)
        for widget in [
            self.mass_value, self.mass_units, self.molar_value, self.molar_units,
            self.mw_value, self.pressure_value, self.pressure_units,
            self.temperature_value, self.temperature_units, self.z_value,
        ]:
            if isinstance(widget, QLineEdit):
                widget.textChanged.connect(self._recalculate)
                widget.returnPressed.connect(self._recalculate)
            else:
                widget.currentTextChanged.connect(self._recalculate)

        self._update_basis_fields()
        self.setLayout(layout)

    def _update_basis_fields(self):
        use_mass = self.basis_combo.currentText() == "Mass flow"
        self.mass_value.setEnabled(use_mass)
        self.mass_units.setEnabled(use_mass)
        self.molar_value.setEnabled(not use_mass)
        self.molar_units.setEnabled(not use_mass)
        self._recalculate()

    def _recalculate(self):
        try:
            mw_g_mol = float(self.mw_value.text())
            if mw_g_mol <= 0:
                raise ValueError("MW must be > 0")
            mw_kg_mol = mw_g_mol / 1000.0

            pressure_pa = self._pressure_to_pa(
                float(self.pressure_value.text()),
                self.pressure_units.currentText(),
            )
            temperature_k = self._temperature_to_k(
                float(self.temperature_value.text()),
                self.temperature_units.currentText(),
            )
            z = float(self.z_value.text())
            if pressure_pa <= 0 or temperature_k <= 0 or z <= 0:
                raise ValueError("Invalid state")

            if self.basis_combo.currentText() == "Mass flow":
                mass_kg_s = self._mass_to_kg_s(
                    float(self.mass_value.text()),
                    self.mass_units.currentText(),
                )
                mol_s = mass_kg_s / mw_kg_mol
            else:
                mol_s = self._molar_to_mol_s(
                    float(self.molar_value.text()),
                    self.molar_units.currentText(),
                )

            r = 8.314462618
            actual_m3_s = mol_s * z * r * temperature_k / pressure_pa
            actual_m3_h = actual_m3_s * 3600.0
            actual_acfm = actual_m3_s * 35.3146667 * 60.0
            density_kg_m3 = (pressure_pa * mw_kg_mol) / (z * r * temperature_k)

            std_t_k = 273.15
            std_p_pa = 101325.0
            std_m3_s = mol_s * r * std_t_k / std_p_pa
            std_density_kg_m3 = (std_p_pa * mw_kg_mol) / (1.0 * r * std_t_k)
            std_nm3_h = std_m3_s * 3600.0
            std_scfd = std_m3_s * 35.3146667 * 86400.0
            std_mmscfd = std_scfd / 1_000_000.0

            self.actual_m3_s.setText(f"{actual_m3_s:.6g}")
            self.actual_m3_h.setText(f"{actual_m3_h:.6g}")
            self.actual_acfm.setText(f"{actual_acfm:.6g}")
            self.density_kg_m3.setText(f"{density_kg_m3:.6g}")
            self.std_density_kg_m3.setText(f"{std_density_kg_m3:.6g}")
            self.std_nm3_h.setText(f"{std_nm3_h:.6g}")
            self.std_scfd.setText(f"{std_scfd:.6g}")
            self.std_mmscfd.setText(f"{std_mmscfd:.6g}")
        except (ValueError, ZeroDivisionError):
            for field in [
                self.actual_m3_s, self.actual_m3_h, self.actual_acfm,
                self.density_kg_m3, self.std_density_kg_m3,
                self.std_nm3_h, self.std_scfd, self.std_mmscfd,
            ]:
                field.setText("")

    @staticmethod
    def _pressure_to_pa(value, unit):
        factors = {
            "Pa": 1.0,
            "kPa": 1000.0,
            "bar": 100000.0,
            "psi": 6894.76,
            "atm": 101325.0,
        }
        return value * factors[unit]

    @staticmethod
    def _temperature_to_k(value, unit):
        if unit == "K":
            return value
        if unit == "C":
            return value + 273.15
        return (value - 32.0) * 5.0 / 9.0 + 273.15

    @staticmethod
    def _mass_to_kg_s(value, unit):
        factors = {
            "kg/s": 1.0,
            "kg/h": 1.0 / 3600.0,
            "g/s": 0.001,
            "g/h": 0.001 / 3600.0,
            "lb/s": 0.453592,
            "lb/h": 0.453592 / 3600.0,
            "ton/h": 1000.0 / 3600.0,
            "ton/d": 1000.0 / 86400.0,
        }
        return value * factors[unit]

    @staticmethod
    def _molar_to_mol_s(value, unit):
        factors = {
            "gmol/s": 1.0,
            "gmol/h": 1.0 / 3600.0,
            "kmol/s": 1000.0,
            "kmol/h": 1000.0 / 3600.0,
            "kmol/d": 1000.0 / 86400.0,
            "lbmol/h": 453.59237 / 3600.0,
            "tonmol/h": 907184.74 / 3600.0,
            "tonmol/d": 907184.74 / 86400.0,
        }
        return value * factors[unit]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Units of Measure Converter")
        self.setWindowIcon(QIcon(resource_path("res/UoM.png")))
        self.setGeometry(100, 100, 500, 350)
        
        # Create stacked widget (replaces tabs)
        self.stack = QStackedWidget()
        
        # Mass tab
        mass_units = ["kg", "g", "mg", "lb", "oz", "ton (metric)", "ton (US)"]
        mass_factors = {
            "kg": 1.0,
            "g": 0.001,
            "mg": 0.000001,
            "lb": 0.453592,
            "oz": 0.0283495,
            "ton (metric)": 1000.0,
            "ton (US)": 907.185
        }
        mass_widget = UnitConverter("Mass", mass_units, mass_factors)
        self.stack.addWidget(mass_widget)
        
        # Mass Flow tab
        mass_flow_units = ["kg/s", "kg/h", "g/s", "lb/s", "lb/h", "ton/h", "ton/d", "KTA", "kton/a"]
        mass_flow_factors = {
            "kg/s": 1.0,
            "kg/h": 1.0 / 3600,
            "g/s": 0.001,
            "lb/s": 0.453592,
            "lb/h": 0.453592 / 3600,
            "ton/h": 1000.0 / 3600,
            "ton/d": 1000.0 / 86400,
            "KTA": 1000000.0 / 31557600,  # kilotonnes per annum to kg/s
            "kton/a": 1000000.0 / 31557600  # kilotonnes per annum to kg/s
        }
        mass_flow_widget = UnitConverter("Mass Flow", mass_flow_units, mass_flow_factors)
        self.stack.addWidget(mass_flow_widget)
        
        # Volumetric Flow tab
        vol_flow_units = ["m³/s", "m³/h", "L/s", "L/min", "L/h", "gal/min", "gal/h", "ft³/min", "bbl (US)/d", "bbl (US)/h"]
        vol_flow_factors = {
            "m³/s": 1.0,
            "m³/h": 1.0 / 3600,
            "L/s": 0.001,
            "L/min": 0.001 / 60,
            "L/h": 0.001 / 3600,
            "gal/min": 0.00378541 / 60,
            "gal/h": 0.00378541 / 3600,
            "ft³/min": 0.0283168 / 60,
            "bbl (US)/d": 0.158987 / 86400,
            "bbl (US)/h": 0.158987 / 3600
        }
        vol_flow_widget = UnitConverter("Volumetric Flow", vol_flow_units, vol_flow_factors)
        self.stack.addWidget(vol_flow_widget)

        # Gas Flow tab (standard/normal volumes)
        gas_flow_widget = GasFlowCalculator()
        self.stack.addWidget(gas_flow_widget)

        # Steam Properties tab
        steam_widget = SteamPropertiesWidget()
        self.stack.addWidget(steam_widget)
        
        # Temperature tab
        temp_widget = TemperatureConverter()
        self.stack.addWidget(temp_widget)
        
        # Pressure tab
        pressure_units = ["Pa", "kPa", "bar", "psi", "atm", "kg/cm²", "mmHg", "torr"]
        pressure_factors = {
            "Pa": 1.0,
            "kPa": 1000.0,
            "bar": 100000.0,
            "psi": 6894.76,
            "atm": 101325.0,
            "kg/cm²": 98066.5,
            "mmHg": 133.322,
            "torr": 133.322
        }
        pressure_widget = UnitConverter("Pressure", pressure_units, pressure_factors)
        self.stack.addWidget(pressure_widget)

        # Density tab
        density_units = ["kg/m³", "g/cm³", "g/mL", "kg/L", "lb/ft³", "lb/in³", "API"]
        density_factors = {
            "kg/m³": 1.0,
            "g/cm³": 1000.0,
            "g/mL": 1000.0,
            "kg/L": 1000.0,
            "lb/ft³": 16.018463,
            "lb/in³": 27679.9
        }
        density_widget = DensityConverter(density_units, density_factors)
        self.stack.addWidget(density_widget)
        
        # Viscosity (Dynamic) tab
        viscosity_units = ["Pa·s", "cP", "P", "lb/(ft·s)", "kg/(m·s)"]
        viscosity_factors = {
            "Pa·s": 1.0,
            "cP": 0.001,
            "P": 0.1,
            "lb/(ft·s)": 1.48816,
            "kg/(m·s)": 1.0
        }
        viscosity_widget = UnitConverter("Dynamic Viscosity", viscosity_units, viscosity_factors)
        self.stack.addWidget(viscosity_widget)
        
        # Thermal Conductivity tab
        thermal_units = ["W/(m·K)", "W/(m·°C)", "BTU/(hr·ft·°F)", "cal/(s·cm·°C)"]
        thermal_factors = {
            "W/(m·K)": 1.0,
            "W/(m·°C)": 1.0,
            "BTU/(hr·ft·°F)": 1.73073,
            "cal/(s·cm·°C)": 418.4
        }
        thermal_widget = UnitConverter("Thermal Conductivity", thermal_units, thermal_factors)
        self.stack.addWidget(thermal_widget)
        
        # Heat Capacity (Specific) tab
        heat_cap_units = ["J/(kg·K)", "J/(kg·°C)", "kJ/(kg·K)", "BTU/(lb·°F)", "cal/(g·°C)", "kcal/(kg·°C)"]
        heat_cap_factors = {
            "J/(kg·K)": 1.0,
            "J/(kg·°C)": 1.0,
            "kJ/(kg·K)": 1000.0,
            "BTU/(lb·°F)": 4186.8,
            "cal/(g·°C)": 4184.0,
            "kcal/(kg·°C)": 4184.0
        }
        heat_cap_widget = UnitConverter("Heat Capacity", heat_cap_units, heat_cap_factors)
        self.stack.addWidget(heat_cap_widget)
        
        # Enthalpy (Specific) tab
        enthalpy_units = ["J/kg", "kJ/kg", "MJ/kg", "BTU/lb", "cal/g", "kcal/kg"]
        enthalpy_factors = {
            "J/kg": 1.0,
            "kJ/kg": 1000.0,
            "MJ/kg": 1000000.0,
            "BTU/lb": 2326.0,
            "cal/g": 4184.0,
            "kcal/kg": 4184.0
        }
        enthalpy_widget = UnitConverter("Enthalpy", enthalpy_units, enthalpy_factors)
        self.stack.addWidget(enthalpy_widget)
        
        # Entropy (Specific) tab
        entropy_units = ["J/(kg·K)", "kJ/(kg·K)", "BTU/(lb·°F)", "cal/(g·K)", "kcal/(kg·K)"]
        entropy_factors = {
            "J/(kg·K)": 1.0,
            "kJ/(kg·K)": 1000.0,
            "BTU/(lb·°F)": 4186.8,
            "cal/(g·K)": 4184.0,
            "kcal/(kg·K)": 4184.0
        }
        entropy_widget = UnitConverter("Entropy", entropy_units, entropy_factors)
        self.stack.addWidget(entropy_widget)
        
        # Surface Tension tab
        surface_tension_units = ["N/m", "mN/m", "dyn/cm", "lbf/in"]
        surface_tension_factors = {
            "N/m": 1.0,
            "mN/m": 0.001,
            "dyn/cm": 0.001,
            "lbf/in": 175.127
        }
        surface_tension_widget = UnitConverter("Surface Tension", surface_tension_units, surface_tension_factors)
        self.stack.addWidget(surface_tension_widget)
        
        # Distance tab
        distance_units = ["m", "km", "cm", "mm", "μm", "nm", "ft", "in", "yd", "mile", "nmi"]
        distance_factors = {
            "m": 1.0,
            "km": 1000.0,
            "cm": 0.01,
            "mm": 0.001,
            "μm": 0.000001,
            "nm": 0.000000001,
            "ft": 0.3048,
            "in": 0.0254,
            "yd": 0.9144,
            "mile": 1609.34,
            "nmi": 1852.0
        }
        distance_widget = UnitConverter("Distance", distance_units, distance_factors)
        self.stack.addWidget(distance_widget)
        
        self.setCentralWidget(self.stack)

        # Build menu bar with logical groups
        menu_bar = self.menuBar()
        basic_menu = menu_bar.addMenu("Basic")
        flow_menu = menu_bar.addMenu("Flow")
        thermo_menu = menu_bar.addMenu("Thermal")
        mech_menu = menu_bar.addMenu("Mechanical")
        special_menu = menu_bar.addMenu("Special")
        help_menu = menu_bar.addMenu("Help")

        actions = [
            ("Mass", 0, basic_menu),
            ("Distance", 14, basic_menu),

            ("Mass Flow", 1, flow_menu),
            ("Volumetric Flow", 2, flow_menu),

            ("Temperature", 5, thermo_menu),
            ("Thermal Conductivity", 9, thermo_menu),
            ("Heat Capacity", 10, thermo_menu),
            ("Enthalpy", 11, thermo_menu),
            ("Entropy", 12, thermo_menu),

            ("Pressure", 6, mech_menu),
            ("Density", 7, mech_menu),
            ("Viscosity", 8, mech_menu),
            ("Surface Tension", 13, mech_menu),

            ("Gas Flow", 3, special_menu),
            ("Steam Properties", 4, special_menu),
        ]

        for text, index, menu in actions:
            action = QAction(text, self)
            action.triggered.connect(lambda checked=False, i=index: self.stack.setCurrentIndex(i))
            menu.addAction(action)

        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

        self.stack.setCurrentIndex(0)

    def show_about(self):
        about_box = QMessageBox(self)
        about_box.setWindowTitle("About")
        about_box.setText(
            "Units of Measure Converter\n"
            "Version: 0.1.0\n"
            "Author: F. de Klerk\n\n"
            "A simple unit conversion tool using PySide6."
        )
        pixmap = QPixmap(resource_path("res/UoM.png"))
        if not pixmap.isNull():
            about_box.setIconPixmap(pixmap.scaled(64, 64, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        about_box.exec()


class TemperatureConverter(QWidget):
    """Special widget for temperature conversion (handles offsets)"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Title
        title_label = QLabel("<h2>Temperature</h2>")
        layout.addWidget(title_label)
        
        # Input section
        input_layout = QHBoxLayout()
        self.input_value = QLineEdit()
        self.input_value.setPlaceholderText("Enter value")
        self.input_unit = QComboBox()
        self.input_unit.addItems(["°C", "°F", "K"])
        input_layout.addWidget(QLabel("From:"))
        input_layout.addWidget(self.input_value)
        input_layout.addWidget(self.input_unit)
        layout.addLayout(input_layout)
        
        # Output section
        output_layout = QHBoxLayout()
        self.output_value = QLineEdit()
        self.output_value.setReadOnly(True)
        self.output_unit = QComboBox()
        self.output_unit.addItems(["°C", "°F", "K"])
        self.output_unit.setCurrentIndex(1)
        output_layout.addWidget(QLabel("To:"))
        output_layout.addWidget(self.output_value)
        output_layout.addWidget(self.output_unit)
        layout.addLayout(output_layout)
        
        # Convert button
        convert_btn = QPushButton("Convert")
        convert_btn.clicked.connect(self.convert)
        layout.addWidget(convert_btn)
        
        # Connect signals
        self.input_value.textChanged.connect(self.convert)
        self.input_unit.currentTextChanged.connect(self.convert)
        self.output_unit.currentTextChanged.connect(self.convert)
        
        layout.addStretch()
        self.setLayout(layout)
    
    def convert(self):
        try:
            value = float(self.input_value.text())
            from_unit = self.input_unit.currentText()
            to_unit = self.output_unit.currentText()
            
            # Convert to Celsius first
            if from_unit == "°C":
                celsius = value
            elif from_unit == "°F":
                celsius = (value - 32) * 5/9
            else:  # K
                celsius = value - 273.15
            
            # Convert from Celsius to target unit
            if to_unit == "°C":
                result = celsius
            elif to_unit == "°F":
                result = celsius * 9/5 + 32
            else:  # K
                result = celsius + 273.15
            
            self.output_value.setText(f"{result:.6g}")
        except ValueError:
            self.output_value.setText("")


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
