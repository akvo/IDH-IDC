import React, { useMemo } from "react";
import { Checkbox, Select, Tag } from "antd";

// Multi-select list with a checkbox per option; selected items
// show as tags that can be removed while editing. Saved values missing
// from the list stay selectable so nothing is lost.
const MultiTagSelector = ({
  value = [],
  onChange,
  disabled = false,
  optionList = [],
  placeholder = "Select options",
  testId = "multi-tag-selector",
  tagTestIdPrefix = "multi-tag",
  ...rest
}) => {
  const selected = useMemo(() => (Array.isArray(value) ? value : []), [value]);

  const options = useMemo(() => {
    const safeOptions = Array.isArray(optionList) ? optionList : [];
    const names = safeOptions.map((option) => option.value);
    const nameSet = new Set(names);
    const selectedSet = new Set(selected);
    const legacy = selected.filter((item) => !nameSet.has(item));
    return [...legacy, ...names].map((name) => ({
      value: name,
      label: (
        <Checkbox checked={selectedSet.has(name)} tabIndex={-1}>
          {name}
        </Checkbox>
      ),
    }));
  }, [optionList, selected]);

  return (
    <Select
      {...rest}
      mode="multiple"
      value={selected}
      onChange={onChange}
      disabled={disabled}
      options={options}
      optionLabelProp="value"
      optionFilterProp="value"
      menuItemSelectedIcon={null}
      showSearch
      placeholder={placeholder}
      className="multi-tag-selector"
      popupClassName="multi-tag-selector-dropdown"
      data-testid={testId}
      tagRender={({ value: item, closable, onClose }) => (
        <Tag
          closable={closable && !disabled}
          onClose={onClose}
          onMouseDown={(e) => {
            // Keep the dropdown closed when removing a tag
            e.preventDefault();
            e.stopPropagation();
          }}
          className="multi-tag"
          data-testid={`${tagTestIdPrefix}-${item}`}
        >
          {item}
        </Tag>
      )}
    />
  );
};

export default MultiTagSelector;
