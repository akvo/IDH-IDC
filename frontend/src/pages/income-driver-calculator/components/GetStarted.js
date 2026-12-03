import React, { useState } from "react";
import { Image, Row, Col, Steps } from "antd";
import "./landingcomp.scss";
import { caseStepItems } from "../../../store/static";
import { Link, useNavigate } from "react-router-dom";
import { routePath } from "../../../components/route";
import { ArrowRightOutlined } from "@ant-design/icons";
import { useWindowDimensions } from "../../../hooks";
import { YOUTUBE_VIDEOS } from "../../../constants/videos";
import {
  YouTubePlayer,
  showIdcAccessRequestModal,
} from "../../../components/utils";
import { UserState } from "../../../store";

const showSeeDemoButton = false;

const GetStarted = () => {
  const navigate = useNavigate();
  const { isMobile } = useWindowDimensions();
  const storeIsAuth = UserState.useState((s) => s.isAuthenticated);
  const userId = UserState.useState((s) => s.id);
  const userActive = UserState.useState((s) => s.active);
  const rawTools = UserState.useState((s) => s.tools);
  const isAuthenticated = Boolean(storeIsAuth || (userId && userActive));
  const hasIdcAccess = Array.isArray(rawTools) && rawTools.includes("idc");
  const [currentStep, setCurrentStep] = useState(0);
  const [currentImage, setCurrentImage] = useState(caseStepItems[0].image);

  const handleOnChangeStep = (val) => {
    setCurrentStep(val);
    setCurrentImage(caseStepItems?.[val]?.image);
  };

  return (
    <div id="get-started" className={isMobile ? "mobile-screen" : ""}>
      <Row
        gutter={isMobile ? [0, 20] : [20, 20]}
        align="top"
        justify="space-between"
      >
        <YouTubePlayer
          videoId={YOUTUBE_VIDEOS.IDC_PRECURSOR.id}
          title={YOUTUBE_VIDEOS.IDC_PRECURSOR.title}
        />
        <Col span={isMobile ? 24 : 16}>
          <h2>
            What is the current income of the farming households?
            <br />
            What is the income gap?
          </h2>
          <p>
            The Income Driver Calculator (IDC) provides a structured approach to
            assessing the income gap and identifying the most impactful income
            drivers for each farmer segment. The tool also analyses how
            diversified income sources affect household income and enables users
            to model various intervention scenarios to evaluate their
            effectiveness in closing the income gap.
          </p>
        </Col>
        <Col
          span={isMobile ? 24 : 8}
          align={isMobile ? "left" : "right"}
          className="get-started-button-wrapper"
        >
          <Row
            align="middle"
            gutter={isMobile ? [10, 32] : [10, 32]}
            style={{ float: isMobile ? "left" : "right" }}
          >
            {showSeeDemoButton ? (
              <Col align="end">
                <Link to="#" className="button button-green">
                  See the demo
                </Link>
              </Col>
            ) : (
              ""
            )}
            <Col align="end">
              {isAuthenticated && hasIdcAccess ? (
                <Link
                  to={routePath.idc.dashboard}
                  className="button button-green-fill"
                >
                  Go to the calculator{" "}
                  <ArrowRightOutlined
                    style={{ fontSize: 12, fontWeight: 900 }}
                  />
                </Link>
              ) : isAuthenticated ? (
                <button
                  type="button"
                  onClick={() =>
                    showIdcAccessRequestModal({ force: true, navigate })
                  }
                  className="button button-green-fill"
                  style={{ cursor: "pointer" }}
                >
                  Request access to the calculator{" "}
                  <ArrowRightOutlined
                    style={{ fontSize: 12, fontWeight: 900 }}
                  />
                </button>
              ) : (
                <Link
                  to={`${routePath.idc.login}?from=idc_landing`}
                  className="button button-green-fill"
                >
                  Log in to the calculator{" "}
                  <ArrowRightOutlined
                    style={{ fontSize: 12, fontWeight: 900 }}
                  />
                </Link>
              )}
            </Col>
          </Row>
        </Col>
      </Row>

      <div className="image-steps-container">
        <div className="image-wrapper">
          <Image src={currentImage} preview={false} style={{ width: "95%" }} />
        </div>
        <div>
          <p>
            <small style={{ fontSize: "13px" }}>
              Click to preview different steps in the IDC analysis
            </small>
          </p>
          <Steps
            direction="vertical"
            items={caseStepItems}
            className="case-step-wrapper"
            size="small"
            onChange={handleOnChangeStep}
            current={currentStep}
          />
        </div>
      </div>
    </div>
  );
};

export default GetStarted;
