import { request } from "@utils";

/**
 * 基座构建权限接口。
 * 页面数据仍是预览，这些请求只确认当前用户有没有对应按钮权限。
 */
const API_PATH = "/tool/cp_base_build";

const silent = { showSuccessMessage: false };

const CpBaseBuildAPI = {
  queryConfig() {
    return request<ApiResponse>({
      url: `${API_PATH}/config/list`,
      method: "get",
    });
  },

  createConfig() {
    return request<ApiResponse>({
      url: `${API_PATH}/config/create`,
      method: "post",
      ...silent,
    });
  },

  updateConfig() {
    return request<ApiResponse>({
      url: `${API_PATH}/config/update`,
      method: "put",
      ...silent,
    });
  },

  deleteConfig() {
    return request<ApiResponse>({
      url: `${API_PATH}/config/delete`,
      method: "delete",
      ...silent,
    });
  },

  build() {
    return request<ApiResponse>({
      url: `${API_PATH}/build`,
      method: "post",
      ...silent,
    });
  },

  deleteBuild() {
    return request<ApiResponse>({
      url: `${API_PATH}/build/delete`,
      method: "delete",
      ...silent,
    });
  },

  download() {
    return request<ApiResponse>({
      url: `${API_PATH}/download`,
      method: "get",
    });
  },

  publish() {
    return request<ApiResponse>({
      url: `${API_PATH}/publish`,
      method: "post",
      ...silent,
    });
  },
};

export default CpBaseBuildAPI;
