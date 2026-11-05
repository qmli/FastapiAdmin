import { request } from "@utils";

/**
 * 许可证记录接口。
 * 列表维护记录。已上传的许可证文件由页面直接下载，不经过通用 JSON 请求。
 */
const API_PATH = "/license/license";

const LicenseAPI = {
  // 分页查询许可证记录
  listLicense(query: LicensePageQuery) {
    return request<ApiResponse<PageResult<LicenseTable>>>({
      url: `${API_PATH}/list`,
      method: "get",
      params: query,
    });
  },

  // 查询单条许可证记录
  detailLicense(id: number) {
    return request<ApiResponse<LicenseTable>>({
      url: `${API_PATH}/detail/${id}`,
      method: "get",
    });
  },

  // 新建许可证记录，密钥可留空由后端写入文件
  createLicense(body: LicenseForm) {
    return request<ApiResponse>({
      url: `${API_PATH}/create`,
      method: "post",
      data: body,
    });
  },

  // 修改许可证记录
  updateLicense(id: number, body: LicenseForm) {
    return request<ApiResponse>({
      url: `${API_PATH}/update/${id}`,
      method: "put",
      data: body,
    });
  },

  // 删除许可证记录
  deleteLicense(body: number[]) {
    return request<ApiResponse>({
      url: `${API_PATH}/delete`,
      method: "delete",
      data: body,
    });
  },

  // 批量启用或停用
  batchLicense(body: BatchType) {
    return request<ApiResponse>({
      url: `${API_PATH}/status/batch`,
      method: "patch",
      data: body,
    });
  },
};

export default LicenseAPI;

/** 列表筛选。查的是记录，不是文件本身。 */
export interface LicensePageQuery extends PageQuery, UserByQueryParams {
  name?: string;
  holder?: string;
  license_key?: string;
  license_type?: string;
  status?: number;
}

/** 通用上传接口返回并写回记录的文件信息。null 表示用户在表单里移除了文件。 */
export interface LicenseFileInfo {
  file_path?: string | null;
  file_name?: string | null;
  origin_name?: string | null;
  file_url?: string | null;
}

/** 一条许可证记录。file_* 在上传文件后才有值。 */
export interface LicenseTable extends BaseType, LicenseFileInfo {
  name?: string;
  license_key?: string;
  holder?: string;
  license_type?: string;
  expire_time?: string;
  status?: number;
  description?: string;
}

/** 新建或修改许可证记录的表单。 */
export interface LicenseForm extends BaseFormType, LicenseFileInfo {
  name?: string;
  license_key?: string;
  holder?: string;
  license_type?: string;
  expire_time?: string;
  status?: number;
  description?: string;
}
