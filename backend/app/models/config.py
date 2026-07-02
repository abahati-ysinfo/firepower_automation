from pydantic import BaseModel


class FirewallConfig(BaseModel):
    base_url: str = "https://192.168.100.50"
    username: str = "admin"
    password_prompt: bool = True
    ssl_verify: bool = False
    timeout_seconds: int = 30


class GlobalConfig(BaseModel):
    virtual_router_name: str = "Global"
    parent_interface_name: str = "inside"
    parent_hardware_name: str = "GigabitEthernet0/1"
    bgp_asn: int = 65550
    bgp_router_id: str = "10.255.255.50"
    menz_asn: int = 65512


class ZoneConfig(BaseModel):
    name: str
    interface_name: str
    vlan: int
    ip: str
    mask: str
    c8000_next_hop: str
    menz_peers: list[str]
    learned_prefix: str


class BGPConfig(BaseModel):
    ebgp_multihop: int = 2
    default_originate: bool = True
    remove_private_as: bool = False
    redistribute_connected: bool = False
    redistribute_static: bool = False
    network_statements: list[str] = []


class Stage4Config(BaseModel):
    firewall: FirewallConfig = FirewallConfig()
    global_config: GlobalConfig = GlobalConfig()
    zones: list[ZoneConfig] = []
    bgp: BGPConfig = BGPConfig()

    class Config:
        # Allow 'global' as a field alias since it's a Python keyword
        populate_by_name = True
