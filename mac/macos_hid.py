"""Direct macOS IOKit reader for the Thrustmaster T98 Ferrari 296 GTB."""

from __future__ import annotations

import ctypes
import sys
from dataclasses import dataclass


IOKIT_PATH = "/System/Library/Frameworks/IOKit.framework/IOKit"
CORE_FOUNDATION_PATH = "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation"

THRUSTMASTER_VENDOR_ID = 0x044F
PRODUCT_HINTS = ("t98", "ferrari 296 gtb")
JOY_POVCENTERED = 0xFFFF

K_CF_STRING_ENCODING_UTF8 = 0x08000100
K_CF_NUMBER_SINT32_TYPE = 3
K_IOHID_REQUEST_TYPE_LISTEN_EVENT = 1
K_IOHID_ACCESS_GRANTED = 0
K_IOHID_ACCESS_DENIED = 1
K_IOHID_ACCESS_UNKNOWN = 2
K_IO_RETURN_SUCCESS = 0
INPUT_ELEMENT_TYPES = {1, 2, 3, 4}

GENERIC_DESKTOP_AXIS_NAMES = {
    0x30: "x",
    0x31: "y",
    0x32: "z",
    0x33: "rx",
    0x34: "ry",
    0x35: "rz",
    0x36: "slider",
    0x37: "dial",
    0x38: "wheel",
}


class MacHIDError(RuntimeError):
    pass


@dataclass(frozen=True)
class HIDElement:
    ref: int
    logical_min: int
    logical_max: int


@dataclass
class HIDDevice:
    ref: int
    name: str
    axes: dict[str, HIDElement]
    buttons: dict[int, HIDElement]
    hat: HIDElement | None
    elements_ref: int


@dataclass
class ControllerState:
    steering: int = 32768
    brake_raw: int = 65535
    accelerator_raw: int = 65535
    buttons: int = 0
    pov: int = JOY_POVCENTERED


class MacHIDControllerBackend:
    """Poll a T98 directly through IOHIDDeviceGetValue."""

    def __init__(self, request_access=True):
        if sys.platform != "darwin":
            raise MacHIDError("The direct IOKit backend only supports macOS.")
        self.io = ctypes.CDLL(IOKIT_PATH)
        self.cf = ctypes.CDLL(CORE_FOUNDATION_PATH)
        self.manager = None
        self.devices: dict[int, HIDDevice] = {}
        self.last_error = ""
        self._cf_refs = []
        self._bind()
        self.product_key = self._cf_string("Product")
        self.access_status = self.check_access()
        if request_access and self.access_status != K_IOHID_ACCESS_GRANTED:
            self.request_access()
            self.access_status = self.check_access()
        if self.access_status == K_IOHID_ACCESS_GRANTED:
            self._open_manager()

    def _bind(self):
        void_p = ctypes.c_void_p
        uint32 = ctypes.c_uint32
        cf_index = ctypes.c_long

        self.io.IOHIDCheckAccess.argtypes = [ctypes.c_int]
        self.io.IOHIDCheckAccess.restype = ctypes.c_int
        self.io.IOHIDRequestAccess.argtypes = [ctypes.c_int]
        self.io.IOHIDRequestAccess.restype = ctypes.c_bool
        self.io.IOHIDManagerCreate.argtypes = [void_p, uint32]
        self.io.IOHIDManagerCreate.restype = void_p
        self.io.IOHIDManagerSetDeviceMatching.argtypes = [void_p, void_p]
        self.io.IOHIDManagerSetDeviceMatching.restype = None
        self.io.IOHIDManagerOpen.argtypes = [void_p, uint32]
        self.io.IOHIDManagerOpen.restype = ctypes.c_int32
        self.io.IOHIDManagerClose.argtypes = [void_p, uint32]
        self.io.IOHIDManagerClose.restype = ctypes.c_int32
        self.io.IOHIDManagerCopyDevices.argtypes = [void_p]
        self.io.IOHIDManagerCopyDevices.restype = void_p
        self.io.IOHIDDeviceOpen.argtypes = [void_p, uint32]
        self.io.IOHIDDeviceOpen.restype = ctypes.c_int32
        self.io.IOHIDDeviceClose.argtypes = [void_p, uint32]
        self.io.IOHIDDeviceClose.restype = ctypes.c_int32
        self.io.IOHIDDeviceGetProperty.argtypes = [void_p, void_p]
        self.io.IOHIDDeviceGetProperty.restype = void_p
        self.io.IOHIDDeviceCopyMatchingElements.argtypes = [void_p, void_p, uint32]
        self.io.IOHIDDeviceCopyMatchingElements.restype = void_p
        self.io.IOHIDDeviceGetValue.argtypes = [void_p, void_p, ctypes.POINTER(void_p)]
        self.io.IOHIDDeviceGetValue.restype = ctypes.c_int32
        self.io.IOHIDElementGetType.argtypes = [void_p]
        self.io.IOHIDElementGetType.restype = uint32
        self.io.IOHIDElementGetUsagePage.argtypes = [void_p]
        self.io.IOHIDElementGetUsagePage.restype = uint32
        self.io.IOHIDElementGetUsage.argtypes = [void_p]
        self.io.IOHIDElementGetUsage.restype = uint32
        self.io.IOHIDElementGetLogicalMin.argtypes = [void_p]
        self.io.IOHIDElementGetLogicalMin.restype = cf_index
        self.io.IOHIDElementGetLogicalMax.argtypes = [void_p]
        self.io.IOHIDElementGetLogicalMax.restype = cf_index
        self.io.IOHIDValueGetIntegerValue.argtypes = [void_p]
        self.io.IOHIDValueGetIntegerValue.restype = cf_index

        self.cf.CFStringCreateWithCString.argtypes = [void_p, ctypes.c_char_p, uint32]
        self.cf.CFStringCreateWithCString.restype = void_p
        self.cf.CFStringGetCString.argtypes = [void_p, ctypes.c_char_p, cf_index, uint32]
        self.cf.CFStringGetCString.restype = ctypes.c_bool
        self.cf.CFNumberCreate.argtypes = [void_p, ctypes.c_int, void_p]
        self.cf.CFNumberCreate.restype = void_p
        self.cf.CFDictionaryCreate.argtypes = [
            void_p,
            ctypes.POINTER(void_p),
            ctypes.POINTER(void_p),
            cf_index,
            void_p,
            void_p,
        ]
        self.cf.CFDictionaryCreate.restype = void_p
        self.cf.CFSetGetCount.argtypes = [void_p]
        self.cf.CFSetGetCount.restype = cf_index
        self.cf.CFSetGetValues.argtypes = [void_p, ctypes.POINTER(void_p)]
        self.cf.CFSetGetValues.restype = None
        self.cf.CFArrayGetCount.argtypes = [void_p]
        self.cf.CFArrayGetCount.restype = cf_index
        self.cf.CFArrayGetValueAtIndex.argtypes = [void_p, cf_index]
        self.cf.CFArrayGetValueAtIndex.restype = void_p
        self.cf.CFRelease.argtypes = [void_p]
        self.cf.CFRelease.restype = None

    def check_access(self):
        return self.io.IOHIDCheckAccess(K_IOHID_REQUEST_TYPE_LISTEN_EVENT)

    def request_access(self):
        return bool(self.io.IOHIDRequestAccess(K_IOHID_REQUEST_TYPE_LISTEN_EVENT))

    @property
    def access_name(self):
        return {
            K_IOHID_ACCESS_GRANTED: "granted",
            K_IOHID_ACCESS_DENIED: "denied",
            K_IOHID_ACCESS_UNKNOWN: "unknown",
        }.get(self.access_status, f"unknown ({self.access_status})")

    @property
    def permission_message(self):
        if self.access_status == K_IOHID_ACCESS_GRANTED:
            return ""
        return (
            "Input Monitoring permission is "
            f"{self.access_name}. Enable WheelMonitorMac or the launching terminal in "
            "System Settings > Privacy & Security > Input Monitoring, then restart it."
        )

    def _cf_string(self, text):
        ref = self.cf.CFStringCreateWithCString(
            None, text.encode("utf-8"), K_CF_STRING_ENCODING_UTF8
        )
        if not ref:
            raise MacHIDError(f"Could not create CFString for {text!r}.")
        self._cf_refs.append(ref)
        return ref

    def _cf_number(self, value):
        number = ctypes.c_int32(value)
        ref = self.cf.CFNumberCreate(None, K_CF_NUMBER_SINT32_TYPE, ctypes.byref(number))
        if not ref:
            raise MacHIDError(f"Could not create CFNumber for {value}.")
        self._cf_refs.append(ref)
        return ref

    def _matching_dictionary(self, **properties):
        count = len(properties)
        keys = (ctypes.c_void_p * count)(*(self._cf_string(key) for key in properties))
        values = (ctypes.c_void_p * count)(
            *(self._cf_number(value) for value in properties.values())
        )
        ref = self.cf.CFDictionaryCreate(None, keys, values, count, None, None)
        if not ref:
            raise MacHIDError("Could not create the HID matching dictionary.")
        self._cf_refs.append(ref)
        return ref

    def _cf_string_value(self, ref):
        if not ref:
            return ""
        buffer = ctypes.create_string_buffer(1024)
        if not self.cf.CFStringGetCString(
            ref, buffer, len(buffer), K_CF_STRING_ENCODING_UTF8
        ):
            return ""
        return buffer.value.decode("utf-8", errors="replace")

    def _set_values(self, ref):
        if not ref:
            return []
        count = self.cf.CFSetGetCount(ref)
        values = (ctypes.c_void_p * count)()
        self.cf.CFSetGetValues(ref, values)
        return [value for value in values if value]

    def _array_values(self, ref):
        if not ref:
            return []
        return [
            self.cf.CFArrayGetValueAtIndex(ref, index)
            for index in range(self.cf.CFArrayGetCount(ref))
        ]

    def _open_manager(self):
        if self.manager:
            return
        self.manager = self.io.IOHIDManagerCreate(None, 0)
        if not self.manager:
            raise MacHIDError("Could not create IOHIDManager.")
        matching = self._matching_dictionary(VendorID=THRUSTMASTER_VENDOR_ID)
        self.io.IOHIDManagerSetDeviceMatching(self.manager, matching)
        result = self.io.IOHIDManagerOpen(self.manager, 0)
        if result != K_IO_RETURN_SUCCESS:
            self.last_error = f"IOHIDManagerOpen failed: 0x{result & 0xFFFFFFFF:08x}"
            self.io.IOHIDManagerClose(self.manager, 0)
            self.manager = None
            raise MacHIDError(self.last_error)

    def _load_device(self, device_ref, name):
        result = self.io.IOHIDDeviceOpen(device_ref, 0)
        if result != K_IO_RETURN_SUCCESS:
            self.last_error = f"IOHIDDeviceOpen failed: 0x{result & 0xFFFFFFFF:08x}"
            return None

        elements_ref = self.io.IOHIDDeviceCopyMatchingElements(device_ref, None, 0)
        axes = {}
        buttons = {}
        hat = None
        for element_ref in self._array_values(elements_ref):
            if self.io.IOHIDElementGetType(element_ref) not in INPUT_ELEMENT_TYPES:
                continue
            usage_page = self.io.IOHIDElementGetUsagePage(element_ref)
            usage = self.io.IOHIDElementGetUsage(element_ref)
            element = HIDElement(
                ref=element_ref,
                logical_min=self.io.IOHIDElementGetLogicalMin(element_ref),
                logical_max=self.io.IOHIDElementGetLogicalMax(element_ref),
            )
            if usage_page == 0x09 and 1 <= usage <= 32:
                buttons[usage] = element
            elif usage_page == 0x01 and usage == 0x39:
                hat = element
            elif usage_page == 0x01 and usage in GENERIC_DESKTOP_AXIS_NAMES:
                axes[GENERIC_DESKTOP_AXIS_NAMES[usage]] = element

        return HIDDevice(device_ref, name, axes, buttons, hat, elements_ref)

    def _refresh_devices(self):
        if self.check_access() != K_IOHID_ACCESS_GRANTED:
            self.access_status = self.check_access()
            return
        if not self.manager:
            self._open_manager()

        devices_ref = self.io.IOHIDManagerCopyDevices(self.manager)
        found_refs = set()
        try:
            for device_ref in self._set_values(devices_ref):
                product_ref = self.io.IOHIDDeviceGetProperty(device_ref, self.product_key)
                name = self._cf_string_value(product_ref)
                if not any(hint in name.lower() for hint in PRODUCT_HINTS):
                    continue
                found_refs.add(device_ref)
                if device_ref not in self.devices:
                    device = self._load_device(device_ref, name)
                    if device:
                        self.devices[device_ref] = device
        finally:
            if devices_ref:
                self.cf.CFRelease(devices_ref)

        for device_ref in set(self.devices) - found_refs:
            device = self.devices.pop(device_ref)
            self.io.IOHIDDeviceClose(device.ref, 0)
            if device.elements_ref:
                self.cf.CFRelease(device.elements_ref)

    def list_controllers(self):
        self.access_status = self.check_access()
        if self.access_status != K_IOHID_ACCESS_GRANTED:
            return []
        try:
            self._refresh_devices()
        except MacHIDError as error:
            self.last_error = str(error)
            return []
        return [(device_ref, device.name) for device_ref, device in self.devices.items()]

    def _value(self, device, element, default):
        if element is None:
            return default
        value_ref = ctypes.c_void_p()
        result = self.io.IOHIDDeviceGetValue(device.ref, element.ref, ctypes.byref(value_ref))
        if result != K_IO_RETURN_SUCCESS or not value_ref.value:
            return default
        return self.io.IOHIDValueGetIntegerValue(value_ref)

    @staticmethod
    def _uint16(value, element, default):
        if element is None or element.logical_max <= element.logical_min:
            return default
        normalized = (value - element.logical_min) / (
            element.logical_max - element.logical_min
        )
        return max(0, min(65535, int(round(normalized * 65535))))

    def read(self, device_id):
        device = self.devices.get(device_id)
        if device is None:
            return None

        steering_element = device.axes.get("x") or device.axes.get("wheel")
        brake_element = device.axes.get("y")
        accelerator_element = (
            device.axes.get("rz")
            or device.axes.get("z")
            or device.axes.get("slider")
        )
        steering = self._uint16(
            self._value(device, steering_element, 32768), steering_element, 32768
        )
        brake = self._uint16(
            self._value(device, brake_element, 65535), brake_element, 65535
        )
        accelerator = self._uint16(
            self._value(device, accelerator_element, 65535),
            accelerator_element,
            65535,
        )

        button_mask = 0
        for number, element in device.buttons.items():
            if number <= 13 and self._value(device, element, 0):
                button_mask |= 1 << (number - 1)

        hat_value = self._value(device, device.hat, -1)
        pov = hat_value * 4500 if 0 <= hat_value <= 7 else JOY_POVCENTERED
        return ControllerState(steering, brake, accelerator, button_mask, pov)

    def close(self):
        for device in self.devices.values():
            self.io.IOHIDDeviceClose(device.ref, 0)
            if device.elements_ref:
                self.cf.CFRelease(device.elements_ref)
        self.devices.clear()
        if self.manager:
            self.io.IOHIDManagerClose(self.manager, 0)
            self.manager = None
        for ref in reversed(self._cf_refs):
            self.cf.CFRelease(ref)
        self._cf_refs.clear()
