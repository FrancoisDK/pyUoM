import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, 
    QHBoxLayout, QTabWidget, QLabel, QLineEdit, 
    QComboBox, QPushButton
)
from PySide6.QtCore import Qt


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


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Units of Measure Converter")
        self.setGeometry(100, 100, 400, 300)
        
        # Create tab widget
        tabs = QTabWidget()
        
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
        tabs.addTab(UnitConverter("Mass", mass_units, mass_factors), "Mass")
        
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
        tabs.addTab(UnitConverter("Mass Flow", mass_flow_units, mass_flow_factors), "Mass Flow")
        
        # Volumetric Flow tab
        vol_flow_units = ["m³/s", "m³/h", "L/s", "L/min", "L/h", "gal/min", "gal/h", "ft³/min"]
        vol_flow_factors = {
            "m³/s": 1.0,
            "m³/h": 1.0 / 3600,
            "L/s": 0.001,
            "L/min": 0.001 / 60,
            "L/h": 0.001 / 3600,
            "gal/min": 0.00378541 / 60,
            "gal/h": 0.00378541 / 3600,
            "ft³/min": 0.0283168 / 60
        }
        tabs.addTab(UnitConverter("Volumetric Flow", vol_flow_units, vol_flow_factors), "Volumetric Flow")
        
        # Temperature tab
        temp_units = ["°C", "°F", "K"]
        # Temperature requires special handling due to offsets
        temp_factors = {
            "°C": 1.0,
            "°F": 1.0,
            "K": 1.0
        }
        temp_widget = TemperatureConverter()
        tabs.addTab(temp_widget, "Temperature")
        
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
        tabs.addTab(UnitConverter("Pressure", pressure_units, pressure_factors), "Pressure")
        
        # Viscosity (Dynamic) tab
        viscosity_units = ["Pa·s", "cP", "P", "lb/(ft·s)", "kg/(m·s)"]
        viscosity_factors = {
            "Pa·s": 1.0,
            "cP": 0.001,
            "P": 0.1,
            "lb/(ft·s)": 1.48816,
            "kg/(m·s)": 1.0
        }
        tabs.addTab(UnitConverter("Dynamic Viscosity", viscosity_units, viscosity_factors), "Viscosity")
        
        # Thermal Conductivity tab
        thermal_units = ["W/(m·K)", "W/(m·°C)", "BTU/(hr·ft·°F)", "cal/(s·cm·°C)"]
        thermal_factors = {
            "W/(m·K)": 1.0,
            "W/(m·°C)": 1.0,
            "BTU/(hr·ft·°F)": 1.73073,
            "cal/(s·cm·°C)": 418.4
        }
        tabs.addTab(UnitConverter("Thermal Conductivity", thermal_units, thermal_factors), "Thermal Conductivity")
        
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
        tabs.addTab(UnitConverter("Heat Capacity", heat_cap_units, heat_cap_factors), "Heat Capacity")
        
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
        tabs.addTab(UnitConverter("Enthalpy", enthalpy_units, enthalpy_factors), "Enthalpy")
        
        # Entropy (Specific) tab
        entropy_units = ["J/(kg·K)", "kJ/(kg·K)", "BTU/(lb·°F)", "cal/(g·K)", "kcal/(kg·K)"]
        entropy_factors = {
            "J/(kg·K)": 1.0,
            "kJ/(kg·K)": 1000.0,
            "BTU/(lb·°F)": 4186.8,
            "cal/(g·K)": 4184.0,
            "kcal/(kg·K)": 4184.0
        }
        tabs.addTab(UnitConverter("Entropy", entropy_units, entropy_factors), "Entropy")
        
        # Surface Tension tab
        surface_tension_units = ["N/m", "mN/m", "dyn/cm", "lbf/in"]
        surface_tension_factors = {
            "N/m": 1.0,
            "mN/m": 0.001,
            "dyn/cm": 0.001,
            "lbf/in": 175.127
        }
        tabs.addTab(UnitConverter("Surface Tension", surface_tension_units, surface_tension_factors), "Surface Tension")
        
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
        tabs.addTab(UnitConverter("Distance", distance_units, distance_factors), "Distance")
        
        self.setCentralWidget(tabs)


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
