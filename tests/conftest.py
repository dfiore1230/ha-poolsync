import os
import sys
import types
from dataclasses import dataclass

aiohttp_mod = types.ModuleType("aiohttp")
aiohttp_mod.ClientSession = type("ClientSession", (), {})
aiohttp_mod.ClientTimeout = lambda **kwargs: types.SimpleNamespace(**kwargs)
aiohttp_mod.ClientError = type("ClientError", (Exception,), {})
sys.modules["aiohttp"] = aiohttp_mod

# Ensure repository root on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Stub custom_components package to avoid executing __init__ modules
custom_components_pkg = types.ModuleType("custom_components")
custom_components_pkg.__path__ = [os.path.join(os.path.dirname(__file__), "..", "custom_components")]
sys.modules.setdefault("custom_components", custom_components_pkg)

poolsync_pkg = types.ModuleType("custom_components.poolsync")
poolsync_pkg.__path__ = [os.path.join(custom_components_pkg.__path__[0], "poolsync")]
sys.modules["custom_components.poolsync"] = poolsync_pkg

# Stub homeassistant modules used by sensor
ha = types.ModuleType("homeassistant")
sys.modules.setdefault("homeassistant", ha)

components = types.ModuleType("homeassistant.components")
sys.modules["homeassistant.components"] = components

sensor_mod = types.ModuleType("homeassistant.components.sensor")
sys.modules["homeassistant.components.sensor"] = sensor_mod

sensor_const_mod = types.ModuleType("homeassistant.components.sensor.const")
sys.modules["homeassistant.components.sensor.const"] = sensor_const_mod

number_mod = types.ModuleType("homeassistant.components.number")
sys.modules["homeassistant.components.number"] = number_mod

switch_mod = types.ModuleType("homeassistant.components.switch")
sys.modules["homeassistant.components.switch"] = switch_mod

binary_sensor_mod = types.ModuleType("homeassistant.components.binary_sensor")
sys.modules["homeassistant.components.binary_sensor"] = binary_sensor_mod

climate_mod = types.ModuleType("homeassistant.components.climate")
sys.modules["homeassistant.components.climate"] = climate_mod

select_mod = types.ModuleType("homeassistant.components.select")
sys.modules["homeassistant.components.select"] = select_mod

button_mod = types.ModuleType("homeassistant.components.button")
sys.modules["homeassistant.components.button"] = button_mod

helpers_mod = types.ModuleType("homeassistant.helpers")
sys.modules["homeassistant.helpers"] = helpers_mod

update_coordinator_mod = types.ModuleType("homeassistant.helpers.update_coordinator")
sys.modules["homeassistant.helpers.update_coordinator"] = update_coordinator_mod

entity_platform_mod = types.ModuleType("homeassistant.helpers.entity_platform")
sys.modules["homeassistant.helpers.entity_platform"] = entity_platform_mod

core_mod = types.ModuleType("homeassistant.core")
sys.modules["homeassistant.core"] = core_mod

config_entries_mod = types.ModuleType("homeassistant.config_entries")
sys.modules["homeassistant.config_entries"] = config_entries_mod

typing_mod = types.ModuleType("homeassistant.helpers.typing")
typing_mod.ConfigType = dict
sys.modules["homeassistant.helpers.typing"] = typing_mod

ha_const_mod = types.ModuleType("homeassistant.const")
sys.modules["homeassistant.const"] = ha_const_mod

class Dummy:
    pass

class SensorEntity:
    pass

@dataclass(frozen=True)
class SensorEntityDescription:
    key: str = ""
    name: str | None = None
    device_class: str | None = None
    native_unit_of_measurement: str | None = None

sensor_mod.SensorEntity = SensorEntity
sensor_mod.SensorEntityDescription = SensorEntityDescription

class SensorDeviceClass:
    TEMPERATURE = "temperature"
    SIGNAL_STRENGTH = "signal_strength"
    DURATION = "duration"
    VOLTAGE = "voltage"
    CURRENT = "current"
    TIMESTAMP = "timestamp"

sensor_const_mod.SensorDeviceClass = SensorDeviceClass
class CoordinatorEntity:
    @classmethod
    def __class_getitem__(cls, item):
        return cls

    def __init__(self, coordinator):
        self.coordinator = coordinator

    @property
    def available(self):
        return self.coordinator.last_update_success

update_coordinator_mod.CoordinatorEntity = CoordinatorEntity
entity_platform_mod.AddEntitiesCallback = Dummy
core_mod.HomeAssistant = Dummy
config_entries_mod.ConfigEntry = Dummy

class UnitOfTemperature:
    CELSIUS = "°C"
    FAHRENHEIT = "°F"

class UnitOfElectricPotential:
    VOLT = "V"

class UnitOfElectricCurrent:
    AMPERE = "A"

class UnitOfTime:
    SECONDS = "s"
    MINUTES = "min"

ha_const_mod.UnitOfTemperature = UnitOfTemperature
ha_const_mod.UnitOfElectricPotential = UnitOfElectricPotential
ha_const_mod.UnitOfElectricCurrent = UnitOfElectricCurrent
ha_const_mod.UnitOfTime = UnitOfTime
ha_const_mod.SIGNAL_STRENGTH_DECIBELS_MILLIWATT = "dBm"
ha_const_mod.PERCENTAGE = "%"


class NumberEntity:
    pass


class NumberMode:
    SLIDER = "slider"
    BOX = "box"


number_mod.NumberEntity = NumberEntity
number_mod.NumberMode = NumberMode
switch_mod.SwitchEntity = type("SwitchEntity", (), {})
binary_sensor_mod.BinarySensorEntity = type("BinarySensorEntity", (), {})


@dataclass(frozen=True)
class BinarySensorEntityDescription:
    key: str = ""
    name: str | None = None
    device_class: str | None = None


binary_sensor_mod.BinarySensorEntityDescription = BinarySensorEntityDescription


class BinarySensorDeviceClass:
    CONNECTIVITY = "connectivity"
    PROBLEM = "problem"


binary_sensor_mod.BinarySensorDeviceClass = BinarySensorDeviceClass
climate_mod.ClimateEntity = type("ClimateEntity", (), {})


class HVACMode:
    OFF = "off"
    HEAT = "heat"
    COOL = "cool"


class ClimateEntityFeature:
    TARGET_TEMPERATURE = 1


climate_mod.HVACMode = HVACMode
climate_mod.ClimateEntityFeature = ClimateEntityFeature
select_mod.SelectEntity = type("SelectEntity", (), {})
button_mod.ButtonEntity = type("ButtonEntity", (), {})


class DataUpdateCoordinator:
    def __class_getitem__(cls, item):
        return cls

    def __init__(self, hass, logger, name, update_interval):
        self.hass = hass
        self.data = None
        self.last_update_success = True

    async def async_request_refresh(self):
        return None

    async def async_config_entry_first_refresh(self):
        self.data = await self._async_update_data()


class UpdateFailed(Exception):
    pass


update_coordinator_mod.DataUpdateCoordinator = DataUpdateCoordinator
update_coordinator_mod.UpdateFailed = UpdateFailed

aiohttp_client_mod = types.ModuleType("homeassistant.helpers.aiohttp_client")
aiohttp_client_mod.async_get_clientsession = lambda hass: None
sys.modules["homeassistant.helpers.aiohttp_client"] = aiohttp_client_mod
