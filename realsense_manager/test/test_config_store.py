import yaml
import pytest

from realsense_manager.config_store import ConfigError, ConfigStore


def test_alias_binding_and_parameters(tmp_path):
    store = ConfigStore(str(tmp_path / 'cameras.yaml'))

    assert store.create_alias('front', 'camera_front', '') == 1
    assert store.set_expected_usb_path('front', '2-3.2') == 2
    assert store.bind_camera('front', '1234') == 3
    assert store.set_parameters(
        'front', {'enable_depth': True, 'depth_module.depth_profile': '640x480x30'}) == 4

    camera = store.snapshot()['cameras']['front']
    assert camera['parameters']['serial_no'] == '1234'
    assert camera['expected_usb_path'] == '2-3.2'
    assert camera['parameters']['enable_depth'] is True
    assert camera['parameters']['camera_name'] == 'camera_front'


def test_serial_number_may_only_have_one_alias(tmp_path):
    store = ConfigStore(str(tmp_path / 'cameras.yaml'))
    store.create_alias('left', 'camera_left', '')
    store.create_alias('right', 'camera_right', '')
    store.bind_camera('left', '1234')

    try:
        store.bind_camera('right', '1234')
    except ConfigError as exc:
        assert 'already bound' in str(exc)
    else:
        raise AssertionError('Duplicate serial binding was accepted')


def test_schema_v1_camera_fields_are_migrated_to_parameters(tmp_path):
    config_path = tmp_path / 'cameras.yaml'
    config_path.write_text(yaml.safe_dump({
        'schema_version': 1,
        'revision': 2,
        'cameras': {
            'head': {
                'enabled': True,
                'serial_no': '1234',
                'camera_name': 'camera_head',
                'camera_namespace': '',
                'parameters': {'enable_depth': True},
            },
        },
    }, sort_keys=False))

    config = ConfigStore(str(config_path)).snapshot()

    assert config['schema_version'] == 2
    assert config['cameras']['head']['parameters']['serial_no'] == '1234'
    assert config['cameras']['head']['parameters']['camera_name'] == 'camera_head'
    assert 'serial_no' not in config['cameras']['head']


def test_camera_name_must_be_unique_for_create_and_update(tmp_path):
    store = ConfigStore(str(tmp_path / 'cameras.yaml'))
    store.create_alias('left', 'camera_left', '')

    with pytest.raises(ConfigError, match='already used by alias left'):
        store.create_alias('head', 'camera_left', '')

    store.create_alias('head', 'camera_head', '')
    with pytest.raises(ConfigError, match='already used by alias left'):
        store.update_alias('head', 'camera_left', '', True)
    with pytest.raises(ConfigError, match='already used by alias left'):
        store.set_parameters('head', {'camera_name': 'camera_left'})


def test_duplicate_camera_name_in_manual_yaml_is_rejected(tmp_path):
    config_path = tmp_path / 'cameras.yaml'
    config_path.write_text(yaml.safe_dump({
        'schema_version': 2,
        'revision': 0,
        'cameras': {
            'left': {'parameters': {'camera_name': 'camera_shared'}},
            'head': {'parameters': {'camera_name': 'camera_shared'}},
        },
    }, sort_keys=False))

    with pytest.raises(ConfigError, match='already used by alias left'):
        ConfigStore(str(config_path)).snapshot()
